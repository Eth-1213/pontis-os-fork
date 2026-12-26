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


# textes des fenêtres de la barre du haut
_CLES_BARRE = ("veille connecte reglages_reseau sortie reglages_son affichage mode_sombre "
               "reglages_affichage batterie en_charge sur_batterie chargee economie reglages_energie "
               "notifications effacer aucune_notification aucun_reseau wifi_coupe pas_de_wifi pas_de_son "
               "maintenant bluetooth bluetooth_coupe pas_de_bluetooth aucun_appareil reglages_bluetooth").split()
_BARRE = {
    "en": "Sleep|Connected|Network Settings…|Output|Sound Settings…|Display|Dark Mode|Display Settings…|Battery|Charging|On battery|Fully charged|Power Saver|Power Settings…|Notifications|Clear|No notifications|No networks found|Wi-Fi is off|No Wi-Fi on this computer|No sound device|now|Bluetooth|Bluetooth is off|No Bluetooth on this computer|No paired devices|Bluetooth Settings…",
    "fr": "Veille|Connecté|Réglages réseau…|Sortie|Réglages du son…|Écran|Mode sombre|Réglages de l’écran…|Batterie|En charge|Sur batterie|Chargée|Économie d’énergie|Réglages d’énergie…|Notifications|Effacer|Aucune notification|Aucun réseau trouvé|Le Wi-Fi est coupé|Pas de Wi-Fi sur cet ordinateur|Aucune sortie son|maintenant|Bluetooth|Le Bluetooth est coupé|Pas de Bluetooth sur cet ordinateur|Aucun appareil associé|Réglages Bluetooth…",
    "de": "Ruhezustand|Verbunden|Netzwerkeinstellungen…|Ausgabe|Toneinstellungen…|Anzeige|Dunkler Modus|Anzeigeeinstellungen…|Batterie|Wird geladen|Batteriebetrieb|Vollständig geladen|Energiesparen|Energieeinstellungen…|Mitteilungen|Löschen|Keine Mitteilungen|Keine Netzwerke gefunden|WLAN ist aus|Kein WLAN auf diesem Computer|Kein Tongerät|jetzt|Bluetooth|Bluetooth ist aus|Kein Bluetooth auf diesem Computer|Keine gekoppelten Geräte|Bluetooth-Einstellungen…",
    "es": "Reposo|Conectado|Ajustes de red…|Salida|Ajustes de sonido…|Pantalla|Modo oscuro|Ajustes de pantalla…|Batería|Cargando|Con batería|Carga completa|Ahorro de energía|Ajustes de energía…|Notificaciones|Borrar|Sin notificaciones|No se encontraron redes|El Wi-Fi está desactivado|Este ordenador no tiene Wi-Fi|Sin dispositivo de sonido|ahora|Bluetooth|El Bluetooth está desactivado|Este ordenador no tiene Bluetooth|No hay dispositivos enlazados|Ajustes de Bluetooth…",
    "it": "Stop|Connesso|Impostazioni di rete…|Uscita|Impostazioni suono…|Schermo|Modalità scura|Impostazioni schermo…|Batteria|In carica|A batteria|Carica completa|Risparmio energetico|Impostazioni energia…|Notifiche|Cancella|Nessuna notifica|Nessuna rete trovata|Il Wi-Fi è disattivato|Questo computer non ha il Wi-Fi|Nessun dispositivo audio|ora|Bluetooth|Il Bluetooth è disattivato|Questo computer non ha il Bluetooth|Nessun dispositivo abbinato|Impostazioni Bluetooth…",
    "pt": "Suspender|Ligado|Definições de rede…|Saída|Definições de som…|Ecrã|Modo escuro|Definições de ecrã…|Bateria|A carregar|A usar bateria|Carga completa|Poupança de energia|Definições de energia…|Notificações|Limpar|Sem notificações|Nenhuma rede encontrada|O Wi-Fi está desligado|Este computador não tem Wi-Fi|Sem dispositivo de som|agora|Bluetooth|O Bluetooth está desligado|Este computador não tem Bluetooth|Sem dispositivos emparelhados|Definições de Bluetooth…",
    "sv": "Vila|Ansluten|Nätverksinställningar…|Utgång|Ljudinställningar…|Skärm|Mörkt läge|Skärminställningar…|Batteri|Laddar|Batteridrift|Fulladdat|Energisparläge|Energiinställningar…|Notiser|Rensa|Inga notiser|Inga nätverk hittades|Wi-Fi är avstängt|Den här datorn saknar Wi-Fi|Ingen ljudenhet|nu|Bluetooth|Bluetooth är avstängt|Den här datorn saknar Bluetooth|Inga parkopplade enheter|Bluetooth-inställningar…",
    "ru": "Сон|Подключено|Настройки сети…|Выход|Настройки звука…|Экран|Тёмный режим|Настройки экрана…|Батарея|Заряжается|От батареи|Заряжена|Энергосбережение|Настройки питания…|Уведомления|Очистить|Нет уведомлений|Сети не найдены|Wi-Fi выключен|На этом компьютере нет Wi-Fi|Нет звукового устройства|сейчас|Bluetooth|Bluetooth выключен|На этом компьютере нет Bluetooth|Нет сопряжённых устройств|Настройки Bluetooth…",
    "ja": "スリープ|接続済み|ネットワーク設定…|出力|サウンド設定…|ディスプレイ|ダークモード|ディスプレイ設定…|バッテリー|充電中|バッテリー使用中|充電完了|省電力|電源設定…|通知|消去|通知はありません|ネットワークが見つかりません|Wi-Fiはオフです|このコンピュータにはWi-Fiがありません|サウンド装置がありません|今|Bluetooth|Bluetoothはオフです|このコンピュータにはBluetoothがありません|ペアリングした機器はありません|Bluetooth設定…",
    "zh": "睡眠|已连接|网络设置…|输出|声音设置…|显示器|深色模式|显示设置…|电池|正在充电|使用电池|已充满|节能模式|电源设置…|通知|清除|没有通知|未找到网络|Wi-Fi已关闭|此电脑没有Wi-Fi|没有声音设备|现在|Bluetooth|蓝牙已关闭|此电脑没有蓝牙|没有已配对的设备|蓝牙设置…",
    "ko": "잠자기|연결됨|네트워크 설정…|출력|사운드 설정…|디스플레이|다크 모드|디스플레이 설정…|배터리|충전 중|배터리 사용 중|완전히 충전됨|절전 모드|전원 설정…|알림|지우기|알림 없음|네트워크를 찾을 수 없음|Wi-Fi가 꺼져 있음|이 컴퓨터에는 Wi-Fi가 없음|사운드 장치 없음|지금|Bluetooth|Bluetooth가 꺼져 있음|이 컴퓨터에는 Bluetooth가 없음|페어링된 기기 없음|Bluetooth 설정…",
    "ar": "السكون|متصل|إعدادات الشبكة…|المخرج|إعدادات الصوت…|الشاشة|الوضع الداكن|إعدادات الشاشة…|البطارية|قيد الشحن|على البطارية|مشحونة بالكامل|توفير الطاقة|إعدادات الطاقة…|الإشعارات|مسح|لا توجد إشعارات|لم يُعثر على شبكات|الواي فاي متوقف|لا يوجد واي فاي في هذا الكمبيوتر|لا يوجد جهاز صوت|الآن|Bluetooth|البلوتوث متوقف|لا يوجد بلوتوث في هذا الكمبيوتر|لا توجد أجهزة مقترنة|إعدادات البلوتوث…",
}
for _langue, _textes in _BARRE.items():
    T[_langue].update(zip(_CLES_BARRE, _textes.split("|"), strict=True))


def textes(environnement=os.environ):
    """Textes de la langue de la session, sinon en anglais."""
    langue = next((environnement[v] for v in ("LC_ALL", "LC_MESSAGES", "LANG") if environnement.get(v)), "en")
    return T.get(langue[:2].lower(), T["en"])
