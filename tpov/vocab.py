# -*- coding: utf-8 -*-
"""Everything the detector can find, as  `label=prompt`  (prompt defaults to label)."""

_GROUPS = {
"people": "person;face=human face",
"vehicle": "car;sports car;suv;pickup truck;van;truck;bus;motorcycle;bicycle;scooter=electric scooter;train;airplane;helicopter;boat;drone;tractor",
"carpart": "license plate=car license plate;wheel=car wheel;headlight=car headlight;taillight=car taillight;steering wheel;speedometer=car dashboard gauge;car logo=car brand emblem;side mirror=car side mirror;car seat",
"worn": "watch=wrist watch;ring=finger ring;necklace;bracelet;earrings;sunglasses;glasses=eyeglasses;hat;cap=baseball cap;beanie;helmet;mask=face mask;tie=necktie;belt;gloves;scarf;"
        "jacket;leather jacket;coat;hoodie;shirt;t-shirt;suit;dress;skirt;jeans;pants;shorts;sneakers;boots;high heels;sandals;"
        "backpack;handbag;suitcase;wallet;umbrella;briefcase",
"sign": "logo=brand logo;sign=store sign;street sign;billboard;poster;flag;banner;stop sign;traffic light;traffic cone;fire hydrant;parking meter;street light;bench;barrier;fence;statue;fountain;bridge;skyscraper;building;house;tower;tent",
"tech": "phone=smartphone;laptop;tablet;computer monitor;tv=television;keyboard;computer mouse;headphones;earbuds;camera;microphone;speaker=loudspeaker;game controller;remote=remote control;game console;charger=power cable;printer;clock;calculator;router",
"kitchen": "bottle;water bottle;can=soda can;cup;coffee cup;mug;wine glass;drinking glass;bowl;plate=dinner plate;fork;knife;spoon;pan=frying pan;pot=cooking pot;kettle;blender;coffee machine;toaster;oven;microwave;refrigerator;sink;stove;deep fryer;"
           "pizza;burger;sandwich;hot dog;fries=french fries;donut;cake;bread;egg;meat;salad;banana;apple;orange;grapes;strawberry;broccoli;carrot;candy;ice cream;protein shaker=shaker bottle",
"home": "chair;couch;armchair;bed;table;desk;shelf;cabinet;drawer;door;window;curtain;mirror;lamp;chandelier;carpet;pillow;blanket;picture frame;painting;vase;potted plant;flower;candle;staircase;elevator;toilet;bathtub;shower",
"object": "book;notebook;newspaper;pen;pencil;scissors;box=cardboard box;bag=plastic bag;shopping bag;credit card;money=banknote;coin;key;lighter;cigarette;vape;toothbrush;hair dryer;perfume=perfume bottle;trash can;broom;ladder;hammer;screwdriver;drill;toolbox;tape;"
          "guitar;piano;drum;violin;toy;teddy bear;balloon;gift box;chess board;playing cards;trophy;sword;gun=handgun;rifle",
"sport": "ball=sports ball;soccer ball;basketball;football=american football;tennis racket;baseball bat;golf club;skateboard;surfboard;snowboard;skis;dumbbell;barbell;weight plate;gym machine;boxing gloves;yoga mat;treadmill;kite;frisbee",
"animal": "dog;cat;horse;cow;sheep;goat;pig;chicken;bird;duck;fish;snake;rat;rabbit;bear;lion;tiger;elephant;zebra;giraffe;monkey;butterfly",
"nature": "tree;palm tree;fire;smoke;moon;swimming pool",
}

LABELS, PROMPTS, GROUP = [], [], {}
for _g, _txt in _GROUPS.items():
    for _item in _txt.split(";"):
        _name, _, _prompt = _item.partition("=")
        LABELS.append(_name)
        PROMPTS.append(_prompt or _name)
        GROUP[_name] = _g

ROAD_VEHICLES = {"car", "sports car", "suv", "pickup truck", "van"}
CLOTHES = {"jacket", "leather jacket", "coat", "hoodie", "shirt", "t-shirt", "suit", "dress",
           "skirt", "jeans", "pants", "shorts"}

# Labels the detector tends to mix up. The identifier re-decides inside the set.
CONFUSABLE = [
    {"watch", "clock", "bracelet", "speedometer", "ring"},
    {"car logo", "logo", "sign", "steering wheel"},
    {"cap", "hat", "beanie", "helmet"},
    {"glasses", "sunglasses"},
    {"cup", "coffee cup", "mug", "drinking glass", "wine glass", "can", "protein shaker", "bottle",
     "water bottle", "perfume"},
    {"phone", "tablet", "remote", "calculator", "wallet"},
    {"laptop", "computer monitor", "tv"},
    {"handbag", "backpack", "briefcase", "suitcase", "bag", "shopping bag"},
    {"sneakers", "boots", "high heels", "sandals"},
    {"jacket", "leather jacket", "coat", "hoodie", "shirt", "t-shirt", "suit", "dress"},
]
CONFUSE = {n: s for s in CONFUSABLE for n in s}

SYNONYMS = {"people": "person", "persons": "person", "man": "person", "woman": "person",
            "men": "person", "women": "person", "guy": "person", "guys": "person",
            "bike": "bicycle", "motorbike": "motorcycle", "plane": "airplane", "sofa": "couch",
            "cell phone": "phone", "plant": "potted plant", "knives": "knife", "watches": "watch",
            "shoes": "sneakers", "shoe": "sneakers", "brand": "logo", "brands": "logo",
            "company": "logo", "monitor": "computer monitor", "screen": "computer monitor",
            "fridge": "refrigerator", "wheels": "wheel", "plates": "license plate"}
