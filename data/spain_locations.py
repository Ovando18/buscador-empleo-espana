"""
Jerarquía territorial de España: Comunidades / Ciudades Autónomas -> Provincias -> Municipios.

Incluye las 17 Comunidades Autónomas, las 2 Ciudades Autónomas (Ceuta y Melilla),
las 50 provincias y los principales municipios de cada provincia (todas las capitales
de provincia incluidas, siempre en primera posición).

Cada comunidad incluye además su código NUTS-2 (usado por EURES para filtrar por región).
"""

from __future__ import annotations

TODA_ESPANA = "Toda España"
TODAS = "Todas"

SPAIN_LOCATIONS: dict[str, dict] = {
    "Andalucía": {
        "nuts": "ES61",
        "provincias": {
            "Almería": ["Almería", "El Ejido", "Roquetas de Mar", "Níjar", "Vícar", "Adra", "Huércal-Overa", "Vera", "Garrucha", "Mojácar"],
            "Cádiz": ["Cádiz", "Jerez de la Frontera", "Algeciras", "San Fernando", "El Puerto de Santa María", "Chiclana de la Frontera", "La Línea de la Concepción", "Sanlúcar de Barrameda", "Puerto Real", "Rota", "Arcos de la Frontera", "Barbate", "Conil de la Frontera"],
            "Córdoba": ["Córdoba", "Lucena", "Puente Genil", "Montilla", "Priego de Córdoba", "Cabra", "Baena", "Palma del Río", "Pozoblanco", "Peñarroya-Pueblonuevo"],
            "Granada": ["Granada", "Motril", "Almuñécar", "Armilla", "Maracena", "Baza", "Loja", "Guadix", "Las Gabias", "Santa Fe", "La Zubia", "Ogíjares"],
            "Huelva": ["Huelva", "Lepe", "Almonte", "Isla Cristina", "Ayamonte", "Moguer", "Cartaya", "Punta Umbría", "Aljaraque", "Valverde del Camino"],
            "Jaén": ["Jaén", "Linares", "Andújar", "Úbeda", "Martos", "Alcalá la Real", "Baeza", "La Carolina", "Bailén", "Torredonjimeno"],
            "Málaga": ["Málaga", "Marbella", "Mijas", "Vélez-Málaga", "Fuengirola", "Torremolinos", "Benalmádena", "Estepona", "Rincón de la Victoria", "Antequera", "Alhaurín de la Torre", "Ronda", "Nerja", "Coín", "Cártama"],
            "Sevilla": ["Sevilla", "Dos Hermanas", "Alcalá de Guadaíra", "Utrera", "Mairena del Aljarafe", "Écija", "La Rinconada", "Los Palacios y Villafranca", "Carmona", "Coria del Río", "Lebrija", "Morón de la Frontera", "Tomares", "Camas", "Bormujos"],
        },
    },
    "Aragón": {
        "nuts": "ES24",
        "provincias": {
            "Huesca": ["Huesca", "Monzón", "Barbastro", "Fraga", "Jaca", "Sabiñánigo", "Binéfar", "Graus"],
            "Teruel": ["Teruel", "Alcañiz", "Andorra", "Calamocha", "Utrillas", "Monreal del Campo", "Valderrobres"],
            "Zaragoza": ["Zaragoza", "Calatayud", "Utebo", "Ejea de los Caballeros", "Tarazona", "Caspe", "La Almunia de Doña Godina", "Cuarte de Huerva", "Zuera", "Alagón", "La Muela"],
        },
    },
    "Principado de Asturias": {
        "nuts": "ES12",
        "provincias": {
            "Asturias": ["Oviedo", "Gijón", "Avilés", "Siero", "Langreo", "Mieres", "Castrillón", "San Martín del Rey Aurelio", "Corvera de Asturias", "Llanera", "Llanes", "Cangas de Onís", "Villaviciosa", "Navia", "Valdés"],
        },
    },
    "Illes Balears": {
        "nuts": "ES53",
        "provincias": {
            "Illes Balears": ["Palma", "Calvià", "Ibiza", "Manacor", "Llucmajor", "Marratxí", "Santa Eulària des Riu", "Inca", "Ciutadella de Menorca", "Maó", "Sant Josep de sa Talaia", "Sant Antoni de Portmany", "Alcúdia", "Felanitx", "Sóller", "Formentera"],
        },
    },
    "Canarias": {
        "nuts": "ES70",
        "provincias": {
            "Las Palmas": ["Las Palmas de Gran Canaria", "Telde", "Santa Lucía de Tirajana", "Arrecife", "San Bartolomé de Tirajana", "Arucas", "Agüimes", "Ingenio", "Puerto del Rosario", "Gáldar", "Mogán", "Tías", "Teguise", "La Oliva", "Pájara"],
            "Santa Cruz de Tenerife": ["Santa Cruz de Tenerife", "San Cristóbal de La Laguna", "Arona", "Adeje", "La Orotava", "Granadilla de Abona", "Los Realejos", "Puerto de la Cruz", "Los Llanos de Aridane", "Santa Cruz de La Palma", "Icod de los Vinos", "Candelaria", "Tacoronte", "San Sebastián de La Gomera", "Valverde"],
        },
    },
    "Cantabria": {
        "nuts": "ES13",
        "provincias": {
            "Cantabria": ["Santander", "Torrelavega", "Castro-Urdiales", "Camargo", "Piélagos", "El Astillero", "Santa Cruz de Bezana", "Laredo", "Santoña", "Los Corrales de Buelna", "Reinosa", "Colindres", "Suances"],
        },
    },
    "Castilla-La Mancha": {
        "nuts": "ES42",
        "provincias": {
            "Albacete": ["Albacete", "Hellín", "Villarrobledo", "Almansa", "La Roda", "Caudete", "Tobarra", "Madrigueras"],
            "Ciudad Real": ["Ciudad Real", "Puertollano", "Tomelloso", "Valdepeñas", "Alcázar de San Juan", "Manzanares", "Daimiel", "La Solana", "Miguelturra", "Campo de Criptana"],
            "Cuenca": ["Cuenca", "Tarancón", "San Clemente", "Quintanar del Rey", "Motilla del Palancar", "Las Pedroñeras", "Mota del Cuervo"],
            "Guadalajara": ["Guadalajara", "Azuqueca de Henares", "Alovera", "Cabanillas del Campo", "El Casar", "Marchamalo", "Sigüenza", "Villanueva de la Torre"],
            "Toledo": ["Toledo", "Talavera de la Reina", "Illescas", "Seseña", "Torrijos", "Sonseca", "Madridejos", "Quintanar de la Orden", "Consuegra", "Ocaña", "Mora", "Yuncos"],
        },
    },
    "Castilla y León": {
        "nuts": "ES41",
        "provincias": {
            "Ávila": ["Ávila", "Arévalo", "Las Navas del Marqués", "Candeleda", "Arenas de San Pedro", "El Tiemblo"],
            "Burgos": ["Burgos", "Miranda de Ebro", "Aranda de Duero", "Briviesca", "Medina de Pomar", "Lerma", "Villarcayo"],
            "León": ["León", "Ponferrada", "San Andrés del Rabanedo", "Villaquilambre", "Astorga", "La Bañeza", "Bembibre", "Villablino", "Sahagún"],
            "Palencia": ["Palencia", "Aguilar de Campoo", "Guardo", "Venta de Baños", "Villamuriel de Cerrato", "Dueñas"],
            "Salamanca": ["Salamanca", "Béjar", "Ciudad Rodrigo", "Santa Marta de Tormes", "Villamayor", "Carbajosa de la Sagrada", "Peñaranda de Bracamonte"],
            "Segovia": ["Segovia", "Cuéllar", "El Espinar", "San Ildefonso", "Palazuelos de Eresma", "Cantalejo"],
            "Soria": ["Soria", "Almazán", "El Burgo de Osma", "Ólvega", "San Leonardo de Yagüe"],
            "Valladolid": ["Valladolid", "Medina del Campo", "Laguna de Duero", "Arroyo de la Encomienda", "Tordesillas", "Íscar", "Tudela de Duero", "Peñafiel", "Simancas"],
            "Zamora": ["Zamora", "Benavente", "Toro", "Morales del Vino", "Puebla de Sanabria", "Fuentesaúco"],
        },
    },
    "Cataluña": {
        "nuts": "ES51",
        "provincias": {
            "Barcelona": ["Barcelona", "L'Hospitalet de Llobregat", "Badalona", "Terrassa", "Sabadell", "Mataró", "Santa Coloma de Gramenet", "Cornellà de Llobregat", "Sant Boi de Llobregat", "Sant Cugat del Vallès", "Rubí", "Manresa", "Vilanova i la Geltrú", "Viladecans", "Castelldefels", "Granollers", "El Prat de Llobregat", "Cerdanyola del Vallès", "Mollet del Vallès", "Martorell", "Vic", "Igualada", "Sitges"],
            "Girona": ["Girona", "Figueres", "Blanes", "Lloret de Mar", "Olot", "Salt", "Palafrugell", "Sant Feliu de Guíxols", "Roses", "Banyoles", "Palamós", "Ripoll"],
            "Lleida": ["Lleida", "Balaguer", "Tàrrega", "Mollerussa", "La Seu d'Urgell", "Cervera", "Solsona", "Vielha e Mijaran"],
            "Tarragona": ["Tarragona", "Reus", "Tortosa", "El Vendrell", "Cambrils", "Salou", "Valls", "Vila-seca", "Calafell", "Amposta", "Sant Carles de la Ràpita", "Torredembarra"],
        },
    },
    "Comunitat Valenciana": {
        "nuts": "ES52",
        "provincias": {
            "Alicante": ["Alicante", "Elche", "Torrevieja", "Orihuela", "Benidorm", "Alcoy", "San Vicente del Raspeig", "Elda", "Dénia", "Petrer", "Villena", "Santa Pola", "Jávea", "Calpe", "Altea", "Crevillent", "Novelda", "Ibi", "Villajoyosa", "Pilar de la Horadada", "Rojales", "Aspe", "Mutxamel", "El Campello"],
            "Castellón": ["Castellón de la Plana", "Vila-real", "Burriana", "Vinaròs", "Benicarló", "Onda", "La Vall d'Uixó", "Almassora", "Benicàssim", "Nules", "Peñíscola", "Segorbe"],
            "Valencia": ["Valencia", "Torrent", "Gandia", "Paterna", "Sagunto", "Mislata", "Burjassot", "Alzira", "Ontinyent", "Aldaia", "Manises", "Xirivella", "Sueca", "Xàtiva", "Alaquàs", "Cullera", "Quart de Poblet", "Catarroja", "Paiporta", "Requena", "Llíria", "Alboraya"],
        },
    },
    "Extremadura": {
        "nuts": "ES43",
        "provincias": {
            "Badajoz": ["Badajoz", "Mérida", "Don Benito", "Almendralejo", "Villanueva de la Serena", "Zafra", "Montijo", "Villafranca de los Barros", "Olivenza", "Jerez de los Caballeros"],
            "Cáceres": ["Cáceres", "Plasencia", "Navalmoral de la Mata", "Coria", "Trujillo", "Miajadas", "Talayuela", "Moraleja"],
        },
    },
    "Galicia": {
        "nuts": "ES11",
        "provincias": {
            "A Coruña": ["A Coruña", "Santiago de Compostela", "Ferrol", "Narón", "Oleiros", "Arteixo", "Carballo", "Ames", "Culleredo", "Ribeira", "Boiro", "Cambre", "Betanzos", "Noia"],
            "Lugo": ["Lugo", "Monforte de Lemos", "Viveiro", "Vilalba", "Burela", "Sarria", "Ribadeo", "Foz", "Chantada"],
            "Ourense": ["Ourense", "Verín", "O Barco de Valdeorras", "O Carballiño", "Xinzo de Limia", "Barbadás", "Celanova", "Ribadavia"],
            "Pontevedra": ["Pontevedra", "Vigo", "Vilagarcía de Arousa", "Redondela", "Cangas", "Marín", "Ponteareas", "Lalín", "O Porriño", "Sanxenxo", "Tui", "Baiona", "Moaña", "Nigrán", "O Grove"],
        },
    },
    "Comunidad de Madrid": {
        "nuts": "ES30",
        "provincias": {
            "Madrid": ["Madrid", "Móstoles", "Alcalá de Henares", "Fuenlabrada", "Leganés", "Getafe", "Alcorcón", "Torrejón de Ardoz", "Parla", "Alcobendas", "Las Rozas de Madrid", "San Sebastián de los Reyes", "Pozuelo de Alarcón", "Rivas-Vaciamadrid", "Coslada", "Valdemoro", "Majadahonda", "Collado Villalba", "Aranjuez", "Arganda del Rey", "Boadilla del Monte", "Pinto", "Colmenar Viejo", "Tres Cantos", "San Fernando de Henares", "Galapagar", "Navalcarnero", "Villaviciosa de Odón", "Ciempozuelos", "Torrelodones"],
        },
    },
    "Región de Murcia": {
        "nuts": "ES62",
        "provincias": {
            "Murcia": ["Murcia", "Cartagena", "Lorca", "Molina de Segura", "Alcantarilla", "Mazarrón", "Cieza", "Águilas", "Yecla", "San Javier", "Torre-Pacheco", "Totana", "Caravaca de la Cruz", "Jumilla", "Las Torres de Cotillas", "San Pedro del Pinatar", "Los Alcázares", "Alhama de Murcia"],
        },
    },
    "Comunidad Foral de Navarra": {
        "nuts": "ES22",
        "provincias": {
            "Navarra": ["Pamplona", "Tudela", "Barañáin", "Burlada", "Egüés", "Zizur Mayor", "Estella-Lizarra", "Tafalla", "Villava", "Ansoáin", "Berriozar", "Corella", "San Adrián"],
        },
    },
    "País Vasco": {
        "nuts": "ES21",
        "provincias": {
            "Álava": ["Vitoria-Gasteiz", "Llodio", "Amurrio", "Salvatierra", "Oyón-Oion", "Iruña de Oca"],
            "Bizkaia": ["Bilbao", "Barakaldo", "Getxo", "Portugalete", "Santurtzi", "Basauri", "Leioa", "Sestao", "Galdakao", "Durango", "Erandio", "Amorebieta-Etxano", "Bermeo", "Mungia", "Gernika-Lumo", "Derio", "Zamudio"],
            "Gipuzkoa": ["Donostia-San Sebastián", "Irun", "Errenteria", "Eibar", "Zarautz", "Arrasate-Mondragón", "Hernani", "Lasarte-Oria", "Tolosa", "Hondarribia", "Bergara", "Beasain", "Azpeitia", "Pasaia", "Andoain"],
        },
    },
    "La Rioja": {
        "nuts": "ES23",
        "provincias": {
            "La Rioja": ["Logroño", "Calahorra", "Arnedo", "Haro", "Alfaro", "Lardero", "Nájera", "Villamediana de Iregua", "Santo Domingo de la Calzada"],
        },
    },
    "Ceuta (Ciudad Autónoma)": {
        "nuts": "ES63",
        "provincias": {
            "Ceuta": ["Ceuta"],
        },
    },
    "Melilla (Ciudad Autónoma)": {
        "nuts": "ES64",
        "provincias": {
            "Melilla": ["Melilla"],
        },
    },
}


# ---------------------------------------------------------------------------
# Funciones de acceso
# ---------------------------------------------------------------------------
def get_comunidades() -> list[str]:
    """Lista de comunidades con la opción 'Toda España' al principio."""
    return [TODA_ESPANA] + sorted(SPAIN_LOCATIONS.keys(), key=_sort_key)


def get_provincias(comunidad: str) -> list[str]:
    """Provincias de una comunidad (o de toda España) con la opción 'Todas'."""
    if comunidad == TODA_ESPANA or comunidad not in SPAIN_LOCATIONS:
        provs = [p for c in SPAIN_LOCATIONS.values() for p in c["provincias"]]
    else:
        provs = list(SPAIN_LOCATIONS[comunidad]["provincias"].keys())
    return [TODAS] + sorted(provs, key=_sort_key)


def get_ciudades(comunidad: str, provincia: str) -> list[str]:
    """Municipios de una provincia con la opción 'Todas'."""
    if provincia == TODAS:
        return [TODAS]
    for com_name, com in SPAIN_LOCATIONS.items():
        if comunidad not in (TODA_ESPANA, com_name):
            continue
        if provincia in com["provincias"]:
            ciudades = com["provincias"][provincia]
            # Capital primero, resto alfabético
            return [TODAS, ciudades[0]] + sorted(ciudades[1:], key=_sort_key)
    return [TODAS]


def get_comunidad_de_provincia(provincia: str) -> str | None:
    for com_name, com in SPAIN_LOCATIONS.items():
        if provincia in com["provincias"]:
            return com_name
    return None


def get_nuts_code(comunidad: str) -> str | None:
    com = SPAIN_LOCATIONS.get(comunidad)
    return com["nuts"] if com else None


def get_location_terms(comunidad: str, provincia: str, ciudad: str, ciudad_libre: str = "") -> list[str]:
    """
    Devuelve los términos geográficos que identifican la selección actual,
    utilizados para filtrar resultados por el campo 'Ubicación'.
    Lista vacía = sin filtro geográfico.
    """
    if ciudad_libre.strip():
        return [ciudad_libre.strip()]
    if ciudad and ciudad != TODAS:
        return [ciudad]
    if provincia and provincia != TODAS:
        com = get_comunidad_de_provincia(provincia)
        terms = [provincia]
        if com:
            terms += SPAIN_LOCATIONS[com]["provincias"][provincia]
        return terms
    if comunidad and comunidad != TODA_ESPANA and comunidad in SPAIN_LOCATIONS:
        com = SPAIN_LOCATIONS[comunidad]
        terms = [comunidad.split(" (")[0]]
        for prov, ciudades in com["provincias"].items():
            terms.append(prov)
            terms.extend(ciudades)
        return terms
    return []


def get_search_location(comunidad: str, provincia: str, ciudad: str, ciudad_libre: str = "") -> str:
    """Texto de ubicación más específico disponible (para buscadores y deep links)."""
    if ciudad_libre.strip():
        return ciudad_libre.strip()
    if ciudad and ciudad != TODAS:
        return ciudad
    if provincia and provincia != TODAS:
        return provincia
    if comunidad and comunidad != TODA_ESPANA:
        # Para comunidades uniprovinciales, la provincia suele funcionar mejor en los portales
        provs = list(SPAIN_LOCATIONS.get(comunidad, {}).get("provincias", {}).keys())
        if len(provs) == 1:
            return provs[0]
        return comunidad.split(" (")[0]
    return "España"


def total_provincias() -> int:
    return sum(len(c["provincias"]) for c in SPAIN_LOCATIONS.values())


def _sort_key(text: str) -> str:
    import unicodedata

    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
