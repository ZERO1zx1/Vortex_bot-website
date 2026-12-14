export const catalog = {
  "classes": [
    {
      "id": "vanguard",
      "name": "Vanguard",
      "icon": "🛡️",
      "role": "Frontline",
      "description": "Тулааны эхний шугамд зогсож, хүчтэй цохилтыг даана.",
      "stats": {
        "strength": 8,
        "agility": 4,
        "intelligence": 3,
        "defense": 7,
        "critical_chance_pct": 5,
        "resistance_pct": 5,
        "max_hp": 120,
        "max_mana": 40
      }
    },
    {
      "id": "assassin",
      "name": "Assassin",
      "icon": "🗡️",
      "role": "Striker",
      "description": "Хурдан хөдөлгөөн, өндөр critical магадлалаар нэг байг онилно.",
      "stats": {
        "strength": 5,
        "agility": 9,
        "intelligence": 4,
        "defense": 3,
        "critical_chance_pct": 15,
        "resistance_pct": 0,
        "max_hp": 95,
        "max_mana": 60
      }
    },
    {
      "id": "arcanist",
      "name": "Arcanist",
      "icon": "🔮",
      "role": "Caster",
      "description": "Aether-ийн урсгалыг ашиглан хүчтэй шид болон хяналт үүсгэнэ.",
      "stats": {
        "strength": 3,
        "agility": 4,
        "intelligence": 10,
        "defense": 3,
        "critical_chance_pct": 8,
        "resistance_pct": 5,
        "max_hp": 85,
        "max_mana": 120
      }
    },
    {
      "id": "guardian",
      "name": "Guardian",
      "icon": "⚔️",
      "role": "Defender",
      "description": "Бат бөх хамгаалалт, эсэргүүцлээр багийн амьд үлдэх чадварыг нэмнэ.",
      "stats": {
        "strength": 4,
        "agility": 4,
        "intelligence": 5,
        "defense": 10,
        "critical_chance_pct": 3,
        "resistance_pct": 15,
        "max_hp": 135,
        "max_mana": 55
      }
    },
    {
      "id": "ranger",
      "name": "Ranger",
      "icon": "🏹",
      "role": "Skirmisher",
      "description": "Алсын зайнаас бай онох, мөрдөх, орчноо ашиглахад сайн.",
      "stats": {
        "strength": 6,
        "agility": 8,
        "intelligence": 4,
        "defense": 5,
        "critical_chance_pct": 10,
        "resistance_pct": 5,
        "max_hp": 100,
        "max_mana": 70
      }
    },
    {
      "id": "technomancer",
      "name": "Technomancer",
      "icon": "⚙️",
      "role": "Controller",
      "description": "Технологи ба Aether-ийг хослуулж, талбарыг удирдана.",
      "stats": {
        "strength": 4,
        "agility": 5,
        "intelligence": 9,
        "defense": 5,
        "critical_chance_pct": 7,
        "resistance_pct": 8,
        "max_hp": 100,
        "max_mana": 100
      }
    }
  ],
  "regions": [
    {
      "id": "neon-district",
      "name": "Neon District",
      "icon": "🌃",
      "min_level": 1,
      "recommended_level": 1,
      "theme": "Цахилгаан хот",
      "description": "Неон гэрэлтэй гудамжинд Aether-ийн анхны ул мөрийг хай."
    },
    {
      "id": "cyber-ruins",
      "name": "Cyber Ruins",
      "icon": "🏚️",
      "min_level": 10,
      "recommended_level": 12,
      "theme": "Эвдэрсэн сүлжээ",
      "description": "Хуучин сүлжээний балгас дотор ашиглагдаагүй технологи нуугдана."
    },
    {
      "id": "astral-forest",
      "name": "Astral Forest",
      "icon": "🌲",
      "min_level": 20,
      "recommended_level": 22,
      "theme": "Оддын ой",
      "description": "Одны гэрэл шингээсэн модод замыг чинь ажиглана."
    },
    {
      "id": "phantom-city",
      "name": "Phantom City",
      "icon": "🌆",
      "min_level": 30,
      "recommended_level": 32,
      "theme": "Манан хот",
      "description": "Хуучин хотын дуу хоолой манан дундуур цуурайтна."
    },
    {
      "id": "frost-citadel",
      "name": "Frost Citadel",
      "icon": "❄️",
      "min_level": 40,
      "recommended_level": 42,
      "theme": "Мөсөн хэрэм",
      "description": "Хүйтэн Aether-ээр хамгаалагдсан өндөр цайз."
    },
    {
      "id": "crimson-desert",
      "name": "Crimson Desert",
      "icon": "🏜️",
      "min_level": 55,
      "recommended_level": 58,
      "theme": "Улаан манхан",
      "description": "Улаан элсний шуурга эртний замуудыг байнга өөрчилнө."
    },
    {
      "id": "shadow-realm",
      "name": "Shadow Realm",
      "icon": "🌑",
      "min_level": 70,
      "recommended_level": 72,
      "theme": "Сүүдрийн хязгаар",
      "description": "Сүүдрийн биетүүдийн мөртэй, чиглэлээ алдахад амар хил."
    },
    {
      "id": "aether-nexus",
      "name": "Aether Nexus",
      "icon": "💠",
      "min_level": 90,
      "recommended_level": 92,
      "theme": "Aether зангилаа",
      "description": "Олон ертөнцийн урсгал нэг цэгт огтлолцоно."
    },
    {
      "id": "void-abyss",
      "name": "Void Abyss",
      "icon": "🕳️",
      "min_level": 120,
      "recommended_level": 125,
      "theme": "Хоосон орон",
      "description": "Хоосон орон зайд дуу чимээ ч алс холоос ирнэ."
    },
    {
      "id": "celestial-kingdom",
      "name": "Celestial Kingdom",
      "icon": "✨",
      "min_level": 160,
      "recommended_level": 170,
      "theme": "Тэнгэрийн хаант улс",
      "description": "Aether-ийн хамгийн өндөр урсгалын дэргэдэх төгсгөлийн бүс."
    }
  ]
};
