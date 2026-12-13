// Pontis Builder : télécharge les morceaux de l'ISO, les réunit et vérifie le résultat. GPL-3.0.
// Compilé avec le compilateur C# fourni par Windows (.NET Framework 4, donc C# 5).
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Drawing;
using System.Drawing.Imaging;
using System.Globalization;
using System.IO;
using System.Net;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using System.Windows.Forms;

class Asset { public string Nom; public string Url; public long Taille; }

static class Coeur
{
    public const string Iso = "pontis-os-amd64.iso";
    const string Api = "https://api.github.com/repos/Gmo657/pontis-os/releases/latest";
    static bool Fr = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName == "fr";
    public static string T(string fr, string en) { return Fr ? fr : en; }

    static WebClient Client()
    {
        var c = new WebClient();
        c.Headers.Add("User-Agent", "PontisBuilder");
        return c;
    }

    static List<Asset> Liste()
    {
        using (var c = Client())
        {
            var json = c.DownloadString(Api);
            var liste = new List<Asset>();
            var motif = "\"name\":\\s*\"(pontis-os-amd64\\.iso\\.(?:part\\d+|sha256))\".*?\"size\":\\s*(\\d+).*?\"browser_download_url\":\\s*\"([^\"]+)\"";
            foreach (Match m in Regex.Matches(json, motif, RegexOptions.Singleline))
                liste.Add(new Asset { Nom = m.Groups[1].Value, Taille = long.Parse(m.Groups[2].Value), Url = m.Groups[3].Value });
            return liste;
        }
    }

    static void Telecharger(Asset a, string dossier, Action<int, string> avance)
    {
        var cible = Path.Combine(dossier, a.Nom);
        if (File.Exists(cible) && new FileInfo(cible).Length == a.Taille && !a.Nom.EndsWith(".sha256")) return;
        var temporaire = cible + ".tmp";
        using (var c = Client())
        using (var source = c.OpenRead(a.Url))
        using (var sortie = File.Create(temporaire))
        {
            var tampon = new byte[1 << 20];
            long fait = 0;
            int n;
            while ((n = source.Read(tampon, 0, tampon.Length)) > 0)
            {
                sortie.Write(tampon, 0, n);
                fait += n;
                avance((int)(100 * fait / Math.Max(1, a.Taille)), T("Téléchargement de ", "Downloading ") + a.Nom);
            }
            if (fait != a.Taille) throw new IOException(T("Téléchargement incomplet. Relancez.", "Incomplete download. Try again."));
        }
        if (File.Exists(cible)) File.Delete(cible);
        File.Move(temporaire, cible);
    }

    // Renvoie le message de fin. Lève une exception en cas de problème.
    public static string Construire(string dossier, Action<int, string> avance)
    {
        Directory.CreateDirectory(dossier);
        avance(0, T("Recherche de la dernière version…", "Looking for the latest version…"));
        List<Asset> assets = null;
        try { assets = Liste(); }
        catch (WebException) { }
        if (assets != null)
            foreach (var a in assets) Telecharger(a, dossier, avance);

        var morceaux = new List<string>();
        for (int i = 0; ; i++)
        {
            var p = Path.Combine(dossier, Iso + ".part" + i.ToString("00"));
            if (!File.Exists(p)) break;
            morceaux.Add(p);
        }
        if (morceaux.Count == 0)
            throw new IOException(T("Aucun morceau trouvé et téléchargement impossible. Vérifiez votre connexion.",
                                    "No part found and download failed. Check your connection."));

        long total = 0;
        foreach (var p in morceaux) total += new FileInfo(p).Length;
        var lecteur = new DriveInfo(Path.GetPathRoot(Path.GetFullPath(dossier)));
        if (lecteur.AvailableFreeSpace < total + (100L << 20))
            throw new IOException(T("Pas assez de place sur le disque.", "Not enough disk space."));

        var iso = Path.Combine(dossier, Iso);
        var essai = iso + ".tmp";
        string empreinte;
        using (var sha = SHA256.Create())
        {
            using (var sortie = File.Create(essai))
            {
                var tampon = new byte[1 << 20];
                long fait = 0;
                foreach (var p in morceaux)
                    using (var source = File.OpenRead(p))
                    {
                        int n;
                        while ((n = source.Read(tampon, 0, tampon.Length)) > 0)
                        {
                            sortie.Write(tampon, 0, n);
                            sha.TransformBlock(tampon, 0, n, null, 0);
                            fait += n;
                            avance((int)(100 * fait / total), T("Assemblage et vérification…", "Joining and checking…"));
                        }
                    }
            }
            sha.TransformFinalBlock(new byte[0], 0, 0);
            empreinte = BitConverter.ToString(sha.Hash).Replace("-", "").ToLowerInvariant();
        }

        var fichier = iso + ".sha256";
        bool verifie = File.Exists(fichier);
        if (verifie && File.ReadAllText(fichier).Trim().Split(' ')[0].ToLowerInvariant() != empreinte)
        {
            File.Delete(essai);
            throw new IOException(T("L'ISO est abîmée ou les morceaux viennent de versions différentes. Supprimez les fichiers .part puis relancez.",
                                    "The ISO is damaged or the parts come from different versions. Delete the .part files and retry."));
        }
        if (File.Exists(iso)) File.Delete(iso);
        File.Move(essai, iso);
        return (verifie ? T("ISO prête et vérifiée :\n", "ISO ready and verified:\n")
                        : T("ISO créée, mais NON vérifiée (empreinte absente) :\n", "ISO created but NOT verified (no checksum):\n")) + iso;
    }
}

class Fenetre : Form
{
    readonly TextBox dossier = new TextBox();
    readonly Button choisir = new Button(), lancer = new Button();
    readonly ProgressBar barre = new ProgressBar();
    readonly Label etat = new Label();
    readonly BackgroundWorker travail = new BackgroundWorker();

    public Fenetre()
    {
        Text = "Pontis Builder";
        ClientSize = new Size(560, 300);
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        BackColor = Color.FromArgb(15, 29, 69);
        ForeColor = Color.White;
        Font = new Font("Segoe UI", 10);

        var titre = new Label { Text = "Pontis OS", Font = new Font("Segoe UI", 24, FontStyle.Bold), AutoSize = true, Location = new Point(24, 18) };
        var aide = new Label { Text = Coeur.T("Un clic : télécharge les morceaux manquants et crée l'ISO (environ 7 Go libres).",
                                              "One click: downloads missing parts and creates the ISO (about 7 GB free)."),
                               Location = new Point(28, 70), Size = new Size(510, 40) };
        dossier.Location = new Point(28, 120); dossier.Width = 390;
        dossier.Text = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
        choisir.Text = Coeur.T("Dossier…", "Folder…"); choisir.Location = new Point(428, 118); choisir.Size = new Size(104, 29);
        lancer.Text = Coeur.T("Créer l'ISO", "Create the ISO"); lancer.Location = new Point(28, 165); lancer.Size = new Size(504, 42);
        lancer.Font = new Font("Segoe UI", 12, FontStyle.Bold);
        foreach (var b in new[] { choisir, lancer })
        {
            b.FlatStyle = FlatStyle.Flat; b.FlatAppearance.BorderSize = 0;
            b.BackColor = Color.FromArgb(46, 196, 182); b.ForeColor = Color.FromArgb(11, 20, 48);
        }
        barre.Location = new Point(28, 222); barre.Size = new Size(504, 14);
        etat.Location = new Point(28, 244); etat.Size = new Size(510, 50);
        Controls.AddRange(new Control[] { titre, aide, dossier, choisir, lancer, barre, etat });

        choisir.Click += delegate
        {
            using (var d = new FolderBrowserDialog { SelectedPath = dossier.Text })
                if (d.ShowDialog(this) == DialogResult.OK) dossier.Text = d.SelectedPath;
        };
        travail.WorkerReportsProgress = true;
        travail.DoWork += delegate(object s, DoWorkEventArgs e)
        {
            int dernier = -1; string texte = null;
            e.Result = Coeur.Construire((string)e.Argument, delegate(int p, string t)
            {
                if (p == dernier && t == texte) return;
                dernier = p; texte = t;
                travail.ReportProgress(Math.Min(100, p), t);
            });
        };
        travail.ProgressChanged += delegate(object s, ProgressChangedEventArgs e)
        {
            barre.Value = e.ProgressPercentage;
            etat.Text = (string)e.UserState + " " + e.ProgressPercentage + " %";
        };
        travail.RunWorkerCompleted += delegate(object s, RunWorkerCompletedEventArgs e)
        {
            lancer.Enabled = choisir.Enabled = dossier.Enabled = true;
            if (e.Error != null)
            {
                etat.Text = "";
                MessageBox.Show(this, e.Error.Message, Text, MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
            else
            {
                etat.Text = Coeur.T("Terminé.", "Done.");
                MessageBox.Show(this, (string)e.Result, Text, MessageBoxButtons.OK, MessageBoxIcon.Information);
            }
        };
        lancer.Click += delegate
        {
            lancer.Enabled = choisir.Enabled = dossier.Enabled = false;
            travail.RunWorkerAsync(dossier.Text);
        };
    }

    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        if (travail.IsBusy && MessageBox.Show(this, Coeur.T("Interrompre la création ?", "Stop now?"), Text,
                MessageBoxButtons.YesNo) == DialogResult.No) e.Cancel = true;
        base.OnFormClosing(e);
    }
}

static class Programme
{
    [STAThread]
    static int Main(string[] args)
    {
        ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072; // TLS 1.2
        // Modes sans interaction, utilisés par les tests automatiques.
        if (args.Length == 2 && args[0] == "--auto")
        {
            try { File.WriteAllText(Path.Combine(args[1], "resultat.txt"), Coeur.Construire(args[1], delegate { })); return 0; }
            catch (Exception ex) { Directory.CreateDirectory(args[1]); File.WriteAllText(Path.Combine(args[1], "resultat.txt"), ex.ToString()); return 1; }
        }
        Application.EnableVisualStyles();
        if (args.Length == 2 && args[0] == "--capture")
        {
            using (var f = new Fenetre())
            {
                f.Show(); Application.DoEvents();
                using (var image = new Bitmap(f.Width, f.Height))
                {
                    f.DrawToBitmap(image, new Rectangle(0, 0, f.Width, f.Height));
                    image.Save(args[1], ImageFormat.Png);
                }
            }
            return 0;
        }
        Application.Run(new Fenetre());
        return 0;
    }
}
