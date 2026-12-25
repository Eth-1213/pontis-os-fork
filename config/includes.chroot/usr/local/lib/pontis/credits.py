"""Crédits des photos de ponts : (nom dans Pontis, titre sur Wikimedia Commons, auteur, licence, fichier Commons).

Le texte complet est dans share/wallpapers/Pontis/CREDITS.txt ; tests/test-parametres.py vérifie que les deux concordent.
"""
PAGE = "https://commons.wikimedia.org/wiki/File:"
LICENCES = {"CC0": "https://creativecommons.org/publicdomain/zero/1.0/",
            **{f"CC BY {v}": f"https://creativecommons.org/licenses/by/{v}/" for v in ("2.0", "3.0", "4.0")},
            **{f"CC BY-SA {v}": f"https://creativecommons.org/licenses/by-sa/{v}/" for v in ("3.0", "4.0")}}


def _pont(nom, titre, auteur, licence, fichier=None):
    return nom, titre, auteur, licence, PAGE + (fichier or titre.replace(" ", "_") + ".jpg")


PONTS = [
    _pont("Tower Bridge", "The Tower Bridge - London - River Thames", "Tony Webster", "CC BY 2.0"),
    _pont("Ada", "Serbia, Belgrade, Ada Bridge 2013-03-17", "Михајло Анђелковић", "CC BY-SA 3.0"),
    _pont("Brooklyn", "Brooklyn-side tower of the Brooklyn Bridge from Brooklyn Bridge Park, New York City",
          "Christian David", "CC BY-SA 4.0"),
    _pont("Calatrava", "Ponte Calatrava Vista Drone Reggio Emilia", "Nicola Tampelloni", "CC BY-SA 4.0"),
    _pont("Chaban-Delmas", "Bordeaux Pont Jacques-Chaban-Delmas 15", "Zairon", "CC BY-SA 4.0"),
    _pont("Erasmus", "Rotterdam, de Erasmusbrug vanaf de Holland-Amerikakade IMG 1164 2022-04-17 19.32",
          "Michielverbeek", "CC BY-SA 4.0"),
    _pont("George Washington", "George Washington Bridge from Englewood Basin NJ2", "Acroterion", "CC BY-SA 4.0"),
    _pont("Golden Gate", "Golden Gate Bridge as seen from Battery East", "© Frank Schulenburg", "CC BY-SA 4.0"),
    _pont("Indian River", "Indian River Inlet Bridge 2020c", "Antony-22", "CC BY-SA 4.0"),
    _pont("Köhlbrand", "Köhlbrandbrücke Ansicht Neuhof 02", "Dirtsc", "CC BY-SA 4.0",
          "K%C3%B6hlbrandbr%C3%BCcke_Ansicht_Neuhof_02.jpg"),
    _pont("Molenbrug", "Kampen, Molenbrug. 28-02-2022. (actm.) 06", "Agnes Monkelbaan", "CC BY-SA 4.0"),
    _pont("Rafael Urdaneta", "Rafael Urdaneta Bridge 4", "Wilfredo Rodríguez (Wilfredor)", "CC0"),
    _pont("Rama VIII", "Rama VIII Bridge from the Bank of Thailand Learning Center, December 2024",
          "Paul_012", "CC BY-SA 4.0"),
    _pont("Rion-Antirion", "C2.35 Ríobrücke", "Falk2", "CC BY-SA 4.0", "C2.35_R%C3%ADobr%C3%BCcke.jpg"),
    _pont("Russky", "Russky Bridge (October 2024)-0 4", "Vyacheslav Bukharov", "CC BY-SA 4.0"),
    _pont("Severin", "Severinsbrücke 2013-08-03-02", "Rolf Heinrich, Köln", "CC BY 3.0",
          "Severinsbr%C3%BCcke_2013-08-03-02.JPG"),
    _pont("Świętokrzyski", "Most Świętokrzyski 2011", "Marcin Białek", "CC BY-SA 3.0",
          "Most_%C5%9Awi%C4%99tokrzyski_2011.jpg"),
    _pont("Vasco da Gama", "Ponte Vasco da Gama at Sunrise", "André B. Matos", "CC BY-SA 4.0"),
    _pont("Yavuz Sultan Selim", "Yavuz Sultan Selim Bridge from Yoros Castle 3", "Joseolgon", "CC BY 4.0"),
    _pont("Zolotoy Rog", "Vladivostok Zolotoy Rog Bay P8050527 2200", "Alexxx1979", "CC BY-SA 4.0"),
]
