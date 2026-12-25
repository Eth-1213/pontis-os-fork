"""Textes des Réglages (barre de côté, fond d’écran, apparence), dans les langues de Pontis."""
import os

from traductions_fichiers import langue

CLES = "titre fond apparence son reseau reseau_avance bluetooth imprimantes disques ecran energie outils apropos fonds pont noir blanc choisir theme clair sombre icones claires sombres auto couleur turquoise bleu violet rose rouge orange jaune vert graphite images illisible".split()
_T = {
    "en": "Settings|Wallpaper|Appearance|Sound|Network|Advanced Network|Bluetooth|Printers|Disks|Display|Sleep and Power|More Settings|About|Wallpapers|Bridge|Black|White|Choose a picture|Theme|Light|Dark|Icons|Light|Dark|Automatic|Accent color|Turquoise|Blue|Purple|Pink|Red|Orange|Yellow|Green|Graphite|Pictures|This file is not a readable picture.",
    "fr": "Réglages|Fond d’écran|Apparence|Son|Réseau|Réseau avancé|Bluetooth|Imprimantes|Disques|Écran|Veille et énergie|Autres réglages|À propos|Fonds d’écran|Pont|Noir|Blanc|Choisir une image|Thème|Clair|Sombre|Icônes|Claires|Sombres|Automatiques|Couleur|Turquoise|Bleu|Violet|Rose|Rouge|Orange|Jaune|Vert|Graphite|Images|Ce fichier n’est pas une image lisible.",
    "de": "Einstellungen|Hintergrundbild|Erscheinungsbild|Ton|Netzwerk|Erweitertes Netzwerk|Bluetooth|Drucker|Laufwerke|Bildschirm|Ruhezustand und Energie|Weitere Einstellungen|Info|Hintergrundbilder|Brücke|Schwarz|Weiß|Bild auswählen|Design|Hell|Dunkel|Symbole|Hell|Dunkel|Automatisch|Akzentfarbe|Türkis|Blau|Violett|Rosa|Rot|Orange|Gelb|Grün|Graphit|Bilder|Diese Datei ist kein lesbares Bild.",
    "es": "Ajustes|Fondo de pantalla|Apariencia|Sonido|Red|Red avanzada|Bluetooth|Impresoras|Discos|Pantalla|Reposo y energía|Más ajustes|Acerca de|Fondos de pantalla|Puente|Negro|Blanco|Elegir una imagen|Tema|Claro|Oscuro|Iconos|Claros|Oscuros|Automáticos|Color de acento|Turquesa|Azul|Violeta|Rosa|Rojo|Naranja|Amarillo|Verde|Grafito|Imágenes|Este archivo no es una imagen legible.",
    "it": "Impostazioni|Sfondo|Aspetto|Suono|Rete|Rete avanzata|Bluetooth|Stampanti|Dischi|Schermo|Sospensione ed energia|Altre impostazioni|Informazioni|Sfondi|Ponte|Nero|Bianco|Scegli un’immagine|Tema|Chiaro|Scuro|Icone|Chiare|Scure|Automatiche|Colore principale|Turchese|Blu|Viola|Rosa|Rosso|Arancione|Giallo|Verde|Grafite|Immagini|Questo file non è un’immagine leggibile.",
    "pt": "Definições|Fundo de ecrã|Aspeto|Som|Rede|Rede avançada|Bluetooth|Impressoras|Discos|Ecrã|Suspensão e energia|Mais definições|Acerca de|Fundos de ecrã|Ponte|Preto|Branco|Escolher uma imagem|Tema|Claro|Escuro|Ícones|Claros|Escuros|Automáticos|Cor de destaque|Turquesa|Azul|Violeta|Rosa|Vermelho|Laranja|Amarelo|Verde|Grafite|Imagens|Este ficheiro não é uma imagem legível.",
    "sv": "Inställningar|Skrivbordsbild|Utseende|Ljud|Nätverk|Avancerat nätverk|Bluetooth|Skrivare|Diskar|Skärm|Vila och energi|Fler inställningar|Om|Skrivbordsbilder|Bron|Svart|Vit|Välj en bild|Tema|Ljust|Mörkt|Ikoner|Ljusa|Mörka|Automatiska|Accentfärg|Turkos|Blå|Lila|Rosa|Röd|Orange|Gul|Grön|Grafit|Bilder|Filen är ingen läsbar bild.",
    "ru": "Настройки|Обои|Оформление|Звук|Сеть|Расширенные сетевые|Bluetooth|Принтеры|Диски|Экран|Сон и питание|Другие настройки|О системе|Обои|Мост|Чёрный|Белый|Выбрать изображение|Тема|Светлая|Тёмная|Значки|Светлые|Тёмные|Автоматически|Цвет акцента|Бирюзовый|Синий|Фиолетовый|Розовый|Красный|Оранжевый|Жёлтый|Зелёный|Графит|Изображения|Этот файл не является изображением.",
    "ja": "設定|壁紙|外観|サウンド|ネットワーク|詳細ネットワーク|Bluetooth|プリンタ|ディスク|ディスプレイ|スリープと電源|その他の設定|情報|壁紙|橋|黒|白|画像を選択|テーマ|ライト|ダーク|アイコン|ライト|ダーク|自動|アクセントカラー|ターコイズ|ブルー|パープル|ピンク|レッド|オレンジ|イエロー|グリーン|グラファイト|画像|このファイルは画像として読み込めません。",
    "zh": "设置|壁纸|外观|声音|网络|高级网络|蓝牙|打印机|磁盘|显示器|睡眠与电源|更多设置|关于|壁纸|桥|黑色|白色|选择图片|主题|浅色|深色|图标|浅色|深色|自动|强调色|青绿色|蓝色|紫色|粉色|红色|橙色|黄色|绿色|石墨色|图片|此文件不是可读取的图片。",
    "ko": "설정|배경화면|모양|사운드|네트워크|고급 네트워크|Bluetooth|프린터|디스크|디스플레이|잠자기 및 전원|기타 설정|정보|배경화면|다리|검정|흰색|사진 선택|테마|라이트|다크|아이콘|라이트|다크|자동|강조 색|청록|파랑|보라|분홍|빨강|주황|노랑|초록|그래파이트|이미지|이 파일은 읽을 수 있는 이미지가 아닙니다.",
    "ar": "الإعدادات|خلفية الشاشة|المظهر|الصوت|الشبكة|الشبكة المتقدمة|Bluetooth|الطابعات|الأقراص|الشاشة|السكون والطاقة|إعدادات أخرى|حول|خلفيات الشاشة|الجسر|أسود|أبيض|اختر صورة|السمة|فاتح|داكن|الأيقونات|فاتحة|داكنة|تلقائي|لون التمييز|فيروزي|أزرق|بنفسجي|وردي|أحمر|برتقالي|أصفر|أخضر|رمادي غامق|الصور|هذا الملف ليس صورة قابلة للقراءة.",
}
T = {code: dict(zip(CLES, texte.split("|"))) for code, texte in _T.items()}


def textes(environnement=os.environ):
    return T[langue(environnement)]
