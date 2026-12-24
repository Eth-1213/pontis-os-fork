"""Textes du bureau (barres, menus, fenêtre Applications) dans les langues de l'assistant de bienvenue."""
import os

CLES = ("bureau fichier edition affichage nouvelle fermer annuler retablir couper copier coller tout_choisir "
        "reduire agrandir plein apropos parametres verrouiller deconnexion redemarrer eteindre "
        "applications toutes outils images internet media jeux systeme autres rien "
        "reseau son recherche").split()

_T = {
    "en": "Desktop|File|Edit|View|New Window|Close Window|Undo|Redo|Cut|Copy|Paste|Select All|"
          "Minimize|Maximize|Full Screen|About This Computer|Settings…|Lock|Log Out|Restart|Shut Down|"
          "Applications|All|Tools|Images|Internet|Media|Games|System|Other|No application found|"
          "Network|Sound|Search",
    "fr": "Bureau|Fichier|Édition|Affichage|Nouvelle fenêtre|Fermer la fenêtre|Annuler|Rétablir|Couper|Copier|Coller|Tout sélectionner|"
          "Réduire|Agrandir|Plein écran|À propos de cet ordinateur|Paramètres…|Verrouiller|Fermer la session|Redémarrer|Éteindre|"
          "Applications|Toutes|Outils|Images|Internet|Multimédia|Jeux|Système|Autres|Aucune application trouvée|"
          "Réseau|Son|Rechercher",
    "de": "Schreibtisch|Datei|Bearbeiten|Darstellung|Neues Fenster|Fenster schließen|Rückgängig|Wiederholen|Ausschneiden|Kopieren|Einfügen|Alles auswählen|"
          "Minimieren|Maximieren|Vollbild|Über diesen Computer|Einstellungen…|Sperren|Abmelden|Neu starten|Ausschalten|"
          "Programme|Alle|Werkzeuge|Bilder|Internet|Medien|Spiele|System|Andere|Kein Programm gefunden|"
          "Netzwerk|Ton|Suchen",
    "es": "Escritorio|Archivo|Edición|Ver|Nueva ventana|Cerrar ventana|Deshacer|Rehacer|Cortar|Copiar|Pegar|Seleccionar todo|"
          "Minimizar|Maximizar|Pantalla completa|Acerca de este ordenador|Ajustes…|Bloquear|Cerrar sesión|Reiniciar|Apagar|"
          "Aplicaciones|Todas|Herramientas|Imágenes|Internet|Multimedia|Juegos|Sistema|Otras|Ninguna aplicación encontrada|"
          "Red|Sonido|Buscar",
    "it": "Scrivania|File|Modifica|Vista|Nuova finestra|Chiudi finestra|Annulla|Ripeti|Taglia|Copia|Incolla|Seleziona tutto|"
          "Riduci|Ingrandisci|Schermo intero|Informazioni su questo computer|Impostazioni…|Blocca|Esci|Riavvia|Spegni|"
          "Applicazioni|Tutte|Strumenti|Immagini|Internet|Multimedia|Giochi|Sistema|Altre|Nessuna applicazione trovata|"
          "Rete|Suono|Cerca",
    "pt": "Área de trabalho|Ficheiro|Editar|Ver|Nova janela|Fechar janela|Anular|Refazer|Cortar|Copiar|Colar|Selecionar tudo|"
          "Minimizar|Maximizar|Ecrã inteiro|Acerca deste computador|Definições…|Bloquear|Terminar sessão|Reiniciar|Desligar|"
          "Aplicações|Todas|Ferramentas|Imagens|Internet|Multimédia|Jogos|Sistema|Outras|Nenhuma aplicação encontrada|"
          "Rede|Som|Pesquisar",
    "sv": "Skrivbord|Arkiv|Redigera|Visa|Nytt fönster|Stäng fönster|Ångra|Gör om|Klipp ut|Kopiera|Klistra in|Markera allt|"
          "Minimera|Maximera|Helskärm|Om den här datorn|Inställningar…|Lås|Logga ut|Starta om|Stäng av|"
          "Program|Alla|Verktyg|Bilder|Internet|Media|Spel|System|Övrigt|Inget program hittades|"
          "Nätverk|Ljud|Sök",
    "ru": "Рабочий стол|Файл|Правка|Вид|Новое окно|Закрыть окно|Отменить|Повторить|Вырезать|Копировать|Вставить|Выбрать всё|"
          "Свернуть|Развернуть|Во весь экран|Об этом компьютере|Настройки…|Заблокировать|Выйти|Перезагрузить|Выключить|"
          "Приложения|Все|Инструменты|Изображения|Интернет|Мультимедиа|Игры|Система|Другие|Приложения не найдены|"
          "Сеть|Звук|Поиск",
    "ja": "デスクトップ|ファイル|編集|表示|新規ウインドウ|ウインドウを閉じる|取り消す|やり直す|カット|コピー|ペースト|すべてを選択|"
          "しまう|最大化|フルスクリーン|このコンピュータについて|設定…|ロック|ログアウト|再起動|電源を切る|"
          "アプリケーション|すべて|ツール|画像|インターネット|メディア|ゲーム|システム|その他|アプリが見つかりません|"
          "ネットワーク|サウンド|検索",
    "zh": "桌面|文件|编辑|显示|新建窗口|关闭窗口|撤销|重做|剪切|拷贝|粘贴|全选|"
          "最小化|最大化|全屏|关于本机|设置…|锁定|注销|重新启动|关机|"
          "应用程序|全部|工具|图像|互联网|媒体|游戏|系统|其他|未找到应用程序|"
          "网络|声音|搜索",
    "ko": "데스크탑|파일|편집|보기|새 창|창 닫기|실행 취소|다시 실행|오려두기|복사|붙여넣기|모두 선택|"
          "최소화|최대화|전체 화면|이 컴퓨터에 관하여|설정…|잠금|로그아웃|다시 시작|시스템 종료|"
          "응용 프로그램|모두|도구|이미지|인터넷|미디어|게임|시스템|기타|앱을 찾을 수 없음|"
          "네트워크|사운드|검색",
    "ar": "سطح المكتب|ملف|تحرير|عرض|نافذة جديدة|إغلاق النافذة|تراجع|إعادة|قص|نسخ|لصق|تحديد الكل|"
          "تصغير|تكبير|ملء الشاشة|حول هذا الكمبيوتر|الإعدادات…|قفل|تسجيل الخروج|إعادة التشغيل|إيقاف التشغيل|"
          "التطبيقات|الكل|أدوات|صور|إنترنت|وسائط|ألعاب|النظام|أخرى|لم يُعثر على أي تطبيق|"
          "الشبكة|الصوت|بحث",
}
T = {langue: dict(zip(CLES, textes.split("|"), strict=True)) for langue, textes in _T.items()}


def textes(environnement=os.environ):
    """Textes de la langue de la session, sinon en anglais."""
    langue = next((environnement[v] for v in ("LC_ALL", "LC_MESSAGES", "LANG") if environnement.get(v)), "en")
    return T.get(langue[:2].lower(), T["en"])
