# -*- coding: utf-8 -*-
"""Names the identifier can put on an object: car models, watches, brands, places."""

CARS = {
"BMW": "M2;M3 E46;M3 G80;M4 G82;M5 F90;M5 G90;M8;3 Series;5 Series;7 Series;X3;X5;X6;X7;XM;i4;i8;Z4;1 Series;M3 E30;M3 E92",
"Mercedes-Benz": "A-Class;C-Class;E-Class;S-Class;CLA;CLS;G-Class;GLC;GLE;GLS;AMG GT;AMG C63;AMG E63;SL;SLS AMG;EQS;Sprinter;AMG One",
"Audi": "A3;A4;A5;A6;A7;A8;Q3;Q5;Q7;Q8;RS3;RS5;RS6 Avant;RS7;R8;TT;e-tron GT;RS Q8",
"Volkswagen": "Golf;Golf GTI;Golf R;Polo;Passat;Tiguan;Touareg;Arteon;Beetle;ID.3;ID.4;Transporter;Scirocco",
"Porsche": "911 Carrera;911 Turbo S;911 GT3;911 GT3 RS;911 GT2 RS;Cayman GT4;718 Boxster;Cayenne;Macan;Panamera;Taycan;918 Spyder;Carrera GT",
"Ferrari": "488;F8 Tributo;SF90 Stradale;296 GTB;812 Superfast;LaFerrari;Roma;Purosangue;458 Italia;F40;Enzo;Portofino;12Cilindri",
"Lamborghini": "Huracan;Aventador;Urus;Revuelto;Gallardo;Murcielago;Countach;Temerario;Veneno",
"McLaren": "720S;765LT;570S;P1;Senna;Artura;600LT;750S;F1",
"Aston Martin": "Vantage;DB11;DBS;DBX;Valkyrie;DB12",
"Bugatti": "Chiron;Veyron;Divo;Tourbillon",
"Pagani": "Zonda;Huayra;Utopia", "Koenigsegg": "Agera;Jesko;Regera;Gemera",
"Bentley": "Continental GT;Bentayga;Flying Spur", "Rolls-Royce": "Phantom;Ghost;Cullinan;Wraith;Spectre",
"Maserati": "MC20;GranTurismo;Ghibli;Levante;Quattroporte", "Alfa Romeo": "Giulia;Stelvio;4C",
"Chevrolet": "Corvette C6;Corvette C7;Corvette C8;Camaro;Silverado;Tahoe;Suburban;Malibu",
"Ford": "Mustang;Mustang GT500;F-150;F-150 Raptor;Focus;Focus RS;Fiesta;GT;Explorer;Bronco;Ranger;Transit;Mustang Mach-E;Kuga",
"Dodge": "Challenger;Charger;Viper;Durango;Ram 1500", "Cadillac": "Escalade;CT5-V;CTS-V",
"Jeep": "Wrangler;Grand Cherokee;Compass;Gladiator", "GMC": "Sierra;Yukon;Hummer EV", "Hummer": "H2",
"Lincoln": "Navigator", "Chrysler": "300C",
"Tesla": "Model S;Model 3;Model X;Model Y;Cybertruck;Roadster",
"Toyota": "Supra MK4;GR Supra;Corolla;GR Yaris;Yaris;Camry;RAV4;Land Cruiser;Hilux;Prius;GT86;AE86;Tacoma;C-HR;Alphard",
"Lexus": "LFA;LC500;IS;RX;LX;RC F", "Honda": "Civic;Civic Type R;Accord;NSX;S2000;CR-V;Jazz",
"Nissan": "GT-R R35;Skyline GT-R R34;Skyline GT-R R32;350Z;370Z;Z;Silvia S15;Patrol;Qashqai;Altima;Juke",
"Mazda": "RX-7;MX-5 Miata;CX-5;Mazda3;RX-8", "Subaru": "WRX STI;BRZ;Forester;Outback",
"Mitsubishi": "Lancer Evolution;Pajero;Outlander;Eclipse", "Suzuki": "Swift;Jimny",
"Hyundai": "i20 N;i30 N;Ioniq 5;Tucson;Elantra;Santa Fe;Kona", "Kia": "Stinger;EV6;Sportage;Sorento;K5;Picanto",
"Genesis": "G70;G80;GV70", "Land Rover": "Defender;Discovery", "Range Rover": "Sport;Evoque;Velar;Autobiography",
"Jaguar": "F-Type;F-Pace;XF;E-Type;I-Pace", "MINI": "Cooper;Countryman", "Volvo": "XC40;XC60;XC90;V60;S60",
"Skoda": "Octavia;Superb;Kodiaq;Fabia", "Seat": "Leon;Ibiza;Ateca", "Cupra": "Formentor;Born",
"Renault": "Clio;Megane RS;Twingo;Captur;5", "Peugeot": "208;308;3008;508", "Citroen": "C3;C4;Berlingo",
"Opel": "Corsa;Astra;Insignia", "Fiat": "500;Panda;Ducato", "Abarth": "595", "Dacia": "Duster;Sandero",
"Smart": "Fortwo", "Lotus": "Emira;Evora;Elise;Exige", "BYD": "Seal;Atto 3;Dolphin", "Xiaomi": "SU7",
"Polestar": "2;3", "Rivian": "R1T;R1S", "Lucid": "Air", "Lada": "Niva;2107",
}

WATCHES = ["Rolex Submariner", "Rolex Datejust", "Rolex Daytona", "Rolex GMT-Master II", "Rolex Day-Date",
"Rolex Oyster Perpetual", "Rolex Explorer", "Rolex Sky-Dweller", "Rolex Yacht-Master", "Omega Speedmaster",
"Omega Seamaster", "Patek Philippe Nautilus", "Patek Philippe Aquanaut", "Patek Philippe Calatrava",
"Audemars Piguet Royal Oak", "Audemars Piguet Royal Oak Offshore", "Richard Mille RM", "Hublot Big Bang",
"Cartier Santos", "Cartier Tank", "Cartier Ballon Bleu", "Breitling Navitimer", "Breitling Chronomat",
"TAG Heuer Carrera", "TAG Heuer Monaco", "TAG Heuer Formula 1", "IWC Portugieser", "IWC Pilot", "Panerai Luminor",
"Vacheron Constantin Overseas", "Jaeger-LeCoultre Reverso", "Tudor Black Bay", "Tissot PRX", "Seiko 5",
"Seiko Prospex", "Casio G-Shock", "Casio F-91W", "Casio Vintage", "Citizen Eco-Drive", "Swatch", "MoonSwatch",
"Fossil", "Daniel Wellington", "Apple Watch", "Apple Watch Ultra", "Samsung Galaxy Watch", "Garmin", "Fitbit",
"Whoop band", "Longines", "Hamilton Khaki", "Zenith Chronomaster", "Michael Kors", "Festina", "Invicta"]

SHOES = ["Nike Air Force 1", "Nike Dunk", "Nike Air Max", "Nike TN Air Max Plus", "Air Jordan 1", "Air Jordan 4",
"Air Jordan 11", "Adidas Samba", "Adidas Superstar", "Adidas Stan Smith", "Adidas Ultraboost", "Adidas Campus",
"Yeezy 350", "Yeezy Slides", "New Balance 550", "New Balance 9060", "New Balance 2002R", "Converse Chuck Taylor",
"Vans Old Skool", "Puma Suede", "Asics Gel", "Salomon XT-6", "Balenciaga Triple S", "Balenciaga Track",
"Golden Goose", "Alexander McQueen Oversized", "On Cloud", "Hoka", "Crocs", "Birkenstock", "Reebok Classic",
"Timberland boots", "Dr. Martens boots", "UGG boots", "Christian Louboutin"]

BAGS = ["Louis Vuitton", "Gucci", "Chanel", "Hermes Birkin", "Hermes Kelly", "Dior", "Prada", "Goyard",
"Balenciaga", "Michael Kors", "Coach", "Telfar", "Longchamp", "Eastpak", "The North Face", "Rimowa", "Herschel",
"Nike", "Adidas", "Fjallraven Kanken", "Saint Laurent", "Fendi", "Celine", "Bottega Veneta"]

PHONES = ["Apple iPhone", "Samsung Galaxy", "Samsung Galaxy Fold", "Google Pixel", "Xiaomi", "OnePlus", "Nothing Phone", "Nokia"]
LAPTOPS = ["Apple MacBook", "Lenovo ThinkPad", "Dell XPS", "HP", "ASUS ROG", "Razer Blade", "Microsoft Surface", "Acer", "MSI"]
HEADPHONES = ["Apple AirPods Max", "Apple AirPods", "Beats", "Sony WH-1000XM", "Bose QuietComfort", "Marshall", "JBL", "Razer", "HyperX", "Sennheiser"]
CONSOLES = ["PlayStation 5", "PlayStation 4", "PlayStation 2", "Xbox Series X", "Xbox controller", "Nintendo Switch", "DualSense controller", "Steam Deck"]
SUNGLASSES = ["Ray-Ban Wayfarer", "Ray-Ban Aviator", "Oakley", "Cartier", "Gucci", "Prada", "Ray-Ban Meta", "Pit Viper", "Versace", "Balenciaga"]
DRINKS = ["Coca-Cola", "Coca-Cola Zero", "Pepsi", "Fanta", "Sprite", "Red Bull", "Monster Energy", "Dr Pepper", "7Up", "Mountain Dew",
"Heineken", "Corona", "Budweiser", "Beck's", "Guinness", "Starbucks", "Fiji water", "Evian", "Volvic", "Gatorade", "Powerade", "Prime Hydration",
"Celsius", "Arizona Iced Tea", "Lipton", "Jack Daniel's", "Hennessy", "Grey Goose", "Dom Perignon", "Moet & Chandon", "Absolut", "Capri-Sun", "Nescafe", "McDonald's", "Dunkin"]
PERFUMES = ["Dior Sauvage", "Bleu de Chanel", "Creed Aventus", "Versace Eros", "Tom Ford", "Jean Paul Gaultier", "YSL", "Armani Acqua di Gio", "Chanel No. 5", "Paco Rabanne 1 Million"]

# Company / brand names that are matched against logos and against text read in the scene.
BRANDS = """Apple;Google;Microsoft;Amazon;Meta;Facebook;Instagram;WhatsApp;TikTok;YouTube;Netflix;Spotify;Twitch;Discord;Reddit;Snapchat;LinkedIn;Pinterest;Uber;Airbnb;PayPal;Visa;Mastercard;American Express;Samsung;Sony;LG;Panasonic;Philips;Bosch;Siemens;Dell;HP;Lenovo;Asus;Acer;MSI;Razer;Logitech;Intel;AMD;NVIDIA;IBM;Oracle;Cisco;Adobe;OpenAI;Huawei;Xiaomi;Canon;Nikon;GoPro;DJI;JBL;Bose;Beats;PlayStation;Xbox;Nintendo;Steam
BMW;Mercedes-Benz;Audi;Volkswagen;Porsche;Ferrari;Lamborghini;McLaren;Aston Martin;Bugatti;Pagani;Koenigsegg;Bentley;Rolls-Royce;Maserati;Alfa Romeo;Chevrolet;Corvette;Ford;Dodge;Cadillac;Jeep;GMC;Tesla;Toyota;Lexus;Honda;Nissan;Mazda;Subaru;Mitsubishi;Suzuki;Hyundai;Kia;Genesis;Land Rover;Range Rover;Jaguar;MINI;Volvo;Skoda;Seat;Cupra;Renault;Peugeot;Citroen;Opel;Fiat;Abarth;Dacia;Smart;Lotus;BYD;Harley-Davidson;Yamaha;Kawasaki;Ducati;KTM;Michelin;Pirelli;Bridgestone;Continental;Goodyear;Brembo;BBS;Shell;BP;Aral;Esso;Total;Mobil;Castrol;Texaco;Chevron
Nike;Adidas;Jordan;Puma;Reebok;New Balance;Asics;Under Armour;Converse;Vans;Fila;Champion;Lacoste;Ralph Lauren;Tommy Hilfiger;Calvin Klein;Levi's;Hugo Boss;Armani;Gucci;Louis Vuitton;Chanel;Dior;Prada;Versace;Balenciaga;Burberry;Hermes;Fendi;Givenchy;Saint Laurent;Moncler;Stone Island;Off-White;Supreme;Stussy;Carhartt;The North Face;Patagonia;Columbia;Canada Goose;Gymshark;YoungLA;Zara;H&M;Uniqlo;Primark;Bershka;Shein;Zalando;Foot Locker;JD Sports;Rolex;Omega;Cartier;Patek Philippe;Audemars Piguet;Hublot;Breitling;TAG Heuer;Tissot;Seiko;Casio;Swatch;Tiffany & Co.;Pandora;Swarovski;Ray-Ban;Oakley;Trapstar;Corteiz;Essentials Fear of God
Coca-Cola;Pepsi;Fanta;Sprite;Red Bull;Monster Energy;Dr Pepper;Heineken;Corona;Budweiser;Guinness;Jack Daniel's;Starbucks;Dunkin;McDonald's;Burger King;KFC;Subway;Pizza Hut;Domino's;Taco Bell;Wendy's;Five Guys;Chipotle;Chick-fil-A;Popeyes;Nestle;Nutella;Oreo;KitKat;Milka;Haribo;Lay's;Pringles;Doritos;Kellogg's;Heinz
Walmart;Target;Costco;IKEA;Lidl;Aldi;Rewe;Edeka;Kaufland;Netto;Penny;dm;Rossmann;MediaMarkt;Saturn;Best Buy;Home Depot;7-Eleven;Carrefour;Tesco;Spar;Sephora;Douglas;Hilton;Marriott;Emirates;Lufthansa;Ryanair;easyJet;Qatar Airways;Etihad;Emaar;DHL;FedEx;UPS;Hermes Paketshop;Deutsche Bahn;Sparkasse;Deutsche Bank;Commerzbank;HSBC;Chase;Bank of America;Santander;Vodafone;Telekom;O2;AT&T;Verizon;T-Mobile;Disney;Warner Bros;Marvel;Lego;FIFA;NBA;NFL;UEFA;Real Madrid;FC Barcelona;Bayern Munich;Manchester United;New York Yankees;Chicago Bulls;Los Angeles Lakers;Ferrari F1;Optimum Nutrition;Gold's Gym;McFit;FitX;Technogym;Life Fitness;Hammer Strength""".replace("\n", ";").split(";")

CAR_BRANDS = list(CARS)

SCENES = {
"CAR INTERIOR": "the inside of a car seen by the driver, steering wheel and dashboard",
"HIGHWAY": "a highway with traffic", "CITY STREET": "a city street", "NIGHT CITY": "a city street at night with lights",
"SKYLINE": "a skyline of skyscrapers", "PARKING LOT": "a parking lot", "PARKING GARAGE": "an underground parking garage",
"ABANDONED BUILDING": "an abandoned concrete building", "GAS STATION": "a gas station", "CAR SHOWROOM": "the indoor showroom of a car dealership", "OUTDOORS": "a car parked outdoors", "NIGHT ROAD": "cars on a road at night",
"VEHICLE CLOSE-UP": "a close-up of a car headlight, grille or wheel", "PORTRAIT": "a close-up portrait of a person",
"RACE TRACK": "a race track", "GARAGE": "a car workshop garage", "TUNNEL": "a road tunnel", "BRIDGE": "a bridge",
"COUNTRY ROAD": "a country road through fields", "MOUNTAINS": "a mountain landscape", "FOREST": "a forest",
"SNOW": "a snowy landscape", "DESERT": "a desert", "BEACH": "a beach", "OPEN SEA": "the sea with boats", "LAKE": "a lake",
"PARK": "a city park", "GARDEN": "a garden", "RESIDENTIAL STREET": "a residential street with houses",
"LIVING ROOM": "a living room", "BEDROOM": "a bedroom", "KITCHEN": "a home kitchen", "BATHROOM": "a bathroom",
"COMMERCIAL KITCHEN": "a fast food restaurant kitchen", "RESTAURANT": "a restaurant", "CAFE": "a cafe", "BAR": "a bar or nightclub",
"GYM": "a gym with weights", "OFFICE": "an office", "CLASSROOM": "a classroom", "LIBRARY": "a library",
"SHOP": "the inside of a shop", "SHOPPING MALL": "a shopping mall", "SUPERMARKET": "a supermarket", "HOTEL LOBBY": "a hotel lobby",
"HOSPITAL": "a hospital", "AIRPORT": "an airport", "TRAIN STATION": "a train station", "BUS STOP": "a bus stop",
"STADIUM": "a stadium", "STUDIO": "a photo studio with a plain background", "CONCERT": "a concert stage",
"SCREEN RECORDING": "a screenshot of a website", "DESK SETUP": "a computer desk setup", "HISTORIC BUILDING": "a historic monument",
}

PLACES = ["Dubai, UAE", "New York City, USA", "Los Angeles, USA", "Miami, USA", "Las Vegas, USA", "Chicago, USA", "San Francisco, USA",
"London, England", "Paris, France", "Berlin, Germany", "Hamburg, Germany", "Munich, Germany", "Frankfurt, Germany", "Cologne, Germany",
"Rome, Italy", "Milan, Italy", "Venice, Italy", "Monaco", "Barcelona, Spain", "Madrid, Spain", "Amsterdam, Netherlands", "Vienna, Austria",
"Zurich, Switzerland", "Prague, Czechia", "Istanbul, Turkey", "Athens, Greece", "Moscow, Russia", "Tokyo, Japan", "Osaka, Japan",
"Seoul, South Korea", "Hong Kong", "Shanghai, China", "Singapore", "Bangkok, Thailand", "Bali, Indonesia", "Kuala Lumpur, Malaysia",
"Mumbai, India", "Sydney, Australia", "Rio de Janeiro, Brazil", "Toronto, Canada", "Cairo, Egypt", "Abu Dhabi, UAE", "Riyadh, Saudi Arabia", "Doha, Qatar"]


AGES = [2, 6, 10, 14, 18, 22, 26, 30, 35, 40, 45, 50, 60, 70, 80]


def catalogs():
    """{catalog: [(name, [prompts])]} - consumed once by tools/build_models.py."""
    def simple(names, noun):
        return [(n, [f"a photo of a {n} {noun}", f"{n} {noun} close-up", f"{n}"]) for n in names]
    cars = []
    for make, models in CARS.items():
        for m in models.split(";"):
            full = f"{make} {m}"
            cars.append((f"{make}|{m}", [f"a photo of a {full}", f"a {full} car", f"{full} on the road"]))
    return {
        "car": cars,
        "watch": simple(WATCHES, "watch"), "shoe": simple(SHOES, "shoes"), "bag": simple(BAGS, "bag"),
        "phone": simple(PHONES, "phone"), "laptop": simple(LAPTOPS, "laptop"),
        "headphones": simple(HEADPHONES, "headphones"), "console": simple(CONSOLES, ""),
        "sunglasses": simple(SUNGLASSES, "sunglasses"), "drink": simple(DRINKS, "drink"),
        "perfume": simple(PERFUMES, "perfume bottle"),
        "brand": [(b, [f"the {b} logo", f"a photo of the {b} logo", f"{b} brand emblem"]) for b in dict.fromkeys(BRANDS)],
        "emblem": [(b, [f"the {b} car logo", f"{b} emblem on a car", f"{b} badge"]) for b in CAR_BRANDS],
        "age": [(str(a), [f"a photo of a {a} year old person", f"a {a} year old man", f"a {a} year old woman"]) for a in AGES],
        "sex": [("male", ["a photo of a man", "a man's face", "a boy"]), ("female", ["a photo of a woman", "a woman's face", "a girl"])],
        "scene": [(k, [f"a photo of {v}", v]) for k, v in SCENES.items()],
        "place": [(p, [f"a photo taken in {p}", f"the skyline of {p}", f"a street in {p}"]) for p in PLACES],
    }


# detector label -> catalog used to name it
LABEL_CATALOG = {"car": "car", "sports car": "car", "suv": "car", "pickup truck": "car", "van": "car",
    "watch": "watch", "sneakers": "shoe", "boots": "shoe", "high heels": "shoe", "sandals": "shoe",
    "handbag": "bag", "backpack": "bag", "suitcase": "bag", "phone": "phone", "laptop": "laptop",
    "headphones": "headphones", "earbuds": "headphones", "game console": "console", "game controller": "console",
    "sunglasses": "sunglasses", "can": "drink", "bottle": "drink", "water bottle": "drink", "coffee cup": "drink",
    "cup": "drink", "perfume": "perfume", "car logo": "emblem", "logo": "brand", "sign": "brand",
    "billboard": "brand", "shopping bag": "brand", "steering wheel": "emblem"}
