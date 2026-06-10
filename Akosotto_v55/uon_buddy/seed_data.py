"""
Akosotto — Database Seeder
CSY2088 Group Project (AI) | 2025-26
Team: Alan Biju · Jamshad Ali Thanduparakkal Karappurath · Mohammed Badru Zhaman · Muhammad Huzaifa Shafique

Seeds:
  - Real UON course catalogue (Computing, Arts, Science, Engineering, Sport, Health, etc.)
  - Real module codes and descriptions linked to courses
  - Campus FAQs & services
  - Demo account (DEMO001 / demo1234)
"""
from database import get_conn, init_db, register_user

# ──────────────────────────────────────────────────────────
#  DATA
# ──────────────────────────────────────────────────────────

COURSES = [
    # (code, name, level, duration, department)
    # ── Computing & Technology ──────────────────────────────────────────────
    ("BSC-CS",    "Computer Science BSc (Hons)",                               "Undergraduate", 3, "Computing"),
    ("BSC-SE",    "Software Engineering BSc (Hons)",                           "Undergraduate", 3, "Computing"),
    ("BSC-WCS",   "Web Development and Cyber Security BSc (Hons)",             "Undergraduate", 3, "Computing"),
    ("BSC-AIDS",  "Artificial Intelligence and Data Science BSc (Hons)",       "Undergraduate", 3, "Computing"),
    ("BSC-BC",    "Business Computing BSc (Hons)",                             "Undergraduate", 3, "Computing"),
    ("BSC-CS-TU", "Computer Science (Top-Up) BSc (Hons)",                      "Undergraduate", 1, "Computing"),
    ("MSC-COMP",  "Computing MSc",                                              "Postgraduate",  1, "Computing"),
    ("MSC-CNE",   "Computing (Computer Networks Engineering) MSc",              "Postgraduate",  1, "Computing"),
    ("MSC-ITS",   "Computing (Internet Technology and Security) MSc",           "Postgraduate",  1, "Computing"),
    ("MSC-CSE",   "Computing (Software Engineering) MSc",                       "Postgraduate",  1, "Computing"),
    # ── Games & Animation ───────────────────────────────────────────────────
    ("BA-ANIM",   "Animation BA (Hons)",                                        "Undergraduate", 3, "Computing"),
    ("BSC-ESP",   "Esports BSc (Hons)",                                         "Undergraduate", 3, "Computing"),
    ("BA-GART",   "Games Art BA (Hons)",                                        "Undergraduate", 3, "Computing"),
    ("BA-GDS",    "Games Design BA (Hons)",                                     "Undergraduate", 3, "Computing"),
    ("BSC-GPROG", "Games Programming BSc (Hons)",                               "Undergraduate", 3, "Computing"),
    # ── Engineering ─────────────────────────────────────────────────────────
    ("BENG-ECE",  "Electronics and Computer Engineering BEng (Hons)",           "Undergraduate", 3, "Engineering"),
    ("BENG-MECH", "Mechanical Engineering BEng (Hons)",                         "Undergraduate", 3, "Engineering"),
    ("BSC-ENG",   "Engineering BSc (Hons)",                                     "Undergraduate", 3, "Engineering"),
    ("MSC-ADM",   "Advanced Design and Manufacturing MSc",                      "Postgraduate",  1, "Engineering"),
    # ── Life Sciences & Health ───────────────────────────────────────────────
    ("BSC-BIOC",  "Biochemistry BSc (Hons)",                                    "Undergraduate", 3, "Life Sciences"),
    ("BSC-BIOL",  "Biological Sciences BSc (Hons)",                             "Undergraduate", 3, "Life Sciences"),
    ("BSC-BMED",  "Biomedical Science BSc (Hons)",                              "Undergraduate", 3, "Life Sciences"),
    ("BSC-HLTH",  "Health Sciences BSc (Hons)",                                 "Undergraduate", 3, "Health"),
    ("BSC-NLM",   "Nutrition and Lifestyle Medicine BSc (Hons)",                "Undergraduate", 3, "Life Sciences"),
    ("BSC-PHARM", "Pharmacology BSc (Hons)",                                    "Undergraduate", 3, "Life Sciences"),
    ("MSC-MOLM",  "Molecular Medicine MSc",                                     "Postgraduate",  1, "Life Sciences"),
    ("BSC-PHYSIO","Physiotherapy BSc (Hons)",                                   "Undergraduate", 3, "Health"),
    ("MSC-PHYSIO","Physiotherapy (pre-registration) MSc",                       "Postgraduate",  2, "Health"),
    # ── Sport ────────────────────────────────────────────────────────────────
    ("BSC-SES",   "Sport and Exercise Science BSc (Hons)",                      "Undergraduate", 3, "Sport"),
    ("BSC-SREH",  "Sport Rehabilitation and Conditioning BSc (Hons)",           "Undergraduate", 3, "Sport"),
    ("BSC-SPCO",  "Sport Coaching BSc (Hons)",                                  "Undergraduate", 3, "Sport"),
    ("BA-PESE",   "Physical Education and Sport BA (Hons)",                     "Undergraduate", 3, "Sport"),
    ("BSC-PSYSE", "Psychological Science of Sport and Exercise BSc (Hons)",     "Undergraduate", 3, "Sport"),
    # ── Geography & Environment ───────────────────────────────────────────────
    ("BSC-GEO",   "Geography BSc (Hons)",                                       "Undergraduate", 3, "Geography"),
    ("BSC-ENV",   "Environmental Science BSc (Hons)",                           "Undergraduate", 3, "Geography"),
    # ── Arts & Design ────────────────────────────────────────────────────────
    ("BA-FA",     "Fine Art BA (Hons)",                                          "Undergraduate", 3, "Arts"),
    ("BA-PHO",    "Photography BA (Hons)",                                       "Undergraduate", 3, "Arts"),
    ("BA-FSH",    "Fashion, Textiles and Footwear BA (Hons)",                    "Undergraduate", 3, "Arts"),
    ("BA-GD",     "Graphic Design BA (Hons)",                                    "Undergraduate", 3, "Arts"),
    ("BA-ILL",    "Illustration BA (Hons)",                                      "Undergraduate", 3, "Arts"),
    ("BA-PD",     "Product Design BA (Hons)",                                    "Undergraduate", 3, "Arts"),
    ("BA-IASD",   "Interior Architecture and Spatial Design BA (Hons)",          "Undergraduate", 3, "Arts"),
    # ── Performing Arts & Music ───────────────────────────────────────────────
    ("BA-ACT",    "Acting for Stage and Screen BA (Hons)",                       "Undergraduate", 3, "Arts"),
    ("BA-HMP",    "Hair Make-Up and Prosthetics for Stage and Screen BA (Hons)", "Undergraduate", 3, "Arts"),
    ("BA-MPROD",  "Music Production BA (Hons)",                                  "Undergraduate", 3, "Arts"),
    ("BA-PMUS",   "Popular Music BA (Hons)",                                     "Undergraduate", 3, "Arts"),
    # ── Marketing & Business ──────────────────────────────────────────────────
    ("BSC-MKT",   "Marketing BSc (Hons)",                                        "Undergraduate", 3, "Business"),
    ("BA-FMKT",   "Fashion Marketing and Promotion BA (Hons)",                   "Undergraduate", 3, "Business"),
    ("BA-MKTM",   "Marketing Management (Top-Up) BA (Hons)",                     "Undergraduate", 1, "Business"),
    ("MSC-IMS",   "International Marketing Strategy MSc",                        "Postgraduate",  1, "Business"),
    # ── New courses (v17 — from real UON pages) ──────────────────────────────
    ("BSC-ENG-TU","Engineering (Top-Up) BSc (Hons)",                             "Undergraduate", 1, "Engineering"),
    ("BSC-NDT",   "Non-Destructive Testing (Top-Up) BSc (Hons)",                 "Undergraduate", 1, "Engineering"),
    ("BSC-PHS",   "Professional Health Studies (Top-Up) BSc",                    "Undergraduate", 1, "Health"),
    ("BA-FA-TU",  "Fine Art (Top-Up) BA (Hons)",                                 "Undergraduate", 1, "Arts"),
    ("BA-FAPD-TU","Fine Art Painting and Drawing (Top-Up) BA (Hons)",            "Undergraduate", 1, "Arts"),
    ("BA-GDS-TU", "Games Design (Top-Up) BA (Hons)",                             "Undergraduate", 1, "Computing"),
    ("BA-MPROD-TU","Music Production (Top-Up) BA (Hons)",                        "Undergraduate", 1, "Arts"),
    ("BA-PMUS-TU","Popular Music (Top-Up) BA (Hons)",                            "Undergraduate", 1, "Arts"),
    ("BA-PHO-TU", "Photography (Top-Up) BA (Hons)",                              "Undergraduate", 1, "Arts"),
    ("BA-FSH-TU", "Fashion, Textiles, Footwear & Accessories (Top-Up) BA (Hons)","Undergraduate", 1, "Arts"),
    ("BA-GCD-TU", "Graphic Communication Design (Top-Up) BA (Hons)",             "Undergraduate", 1, "Arts"),
    ("BA-ILL-TU", "Illustration (Top-Up) BA (Hons)",                             "Undergraduate", 1, "Arts"),
    ("BA-IASD-TU","Interior Architecture and Spatial Design (Top-Up) BA (Hons)", "Undergraduate", 1, "Arts"),
    ("BA-PD-TU",  "Product Design (Top-Up) BA (Hons)",                           "Undergraduate", 1, "Arts"),
    ("MSC-SPORT", "Sport and Exercise MRes",                                      "Postgraduate",  1, "Sport"),
    ("MSC-PUBH",  "Public Health MSc",                                            "Postgraduate",  1, "Health"),
    ("MA-EDU",    "Education MA",                                                  "Postgraduate",  1, "Education"),
    # ── Business & Management ────────────────────────────────────────────────
    ("BA-BM",     "Business Management BA (Hons)",                                "Undergraduate", 3, "Business"),
    ("BSC-AF",    "Accounting and Finance BSc (Hons)",                            "Undergraduate", 3, "Business"),
    ("BSC-FIN",   "Finance BSc (Hons)",                                           "Undergraduate", 3, "Business"),
    ("BA-HRM",    "Human Resource Management BA (Hons)",                          "Undergraduate", 3, "Business"),
    ("BA-IB",     "International Business BA (Hons)",                             "Undergraduate", 3, "Business"),
    ("BA-ENT",    "Entrepreneurship BA (Hons)",                                   "Undergraduate", 3, "Business"),
    ("BA-BM-TU",  "Business Management (Top-Up) BA (Hons)",                       "Undergraduate", 1, "Business"),
    ("MSC-BM",    "Business Management MSc",                                      "Postgraduate",  1, "Business"),
    ("MSC-HRM",   "Human Resource Management MSc",                                "Postgraduate",  1, "Business"),
    ("MBA",       "Master of Business Administration (MBA)",                      "Postgraduate",  1, "Business"),
    # ── Law & Criminology ─────────────────────────────────────────────────────
    ("LLB-LAW",   "Law LLB (Hons)",                                               "Undergraduate", 3, "Law"),
    ("BA-CRIM",   "Criminology BA (Hons)",                                        "Undergraduate", 3, "Law"),
    ("BA-CRLAW",  "Criminology and Law BA (Hons)",                                "Undergraduate", 3, "Law"),
    ("BA-CRIMSOC","Criminology and Sociology BA (Hons)",                          "Undergraduate", 3, "Law"),
    ("LLM",       "Law LLM",                                                      "Postgraduate",  1, "Law"),
    ("MSC-CRIM",  "Criminology MSc",                                              "Postgraduate",  1, "Law"),
    # ── Nursing & Allied Health ───────────────────────────────────────────────
    ("BSC-NURS",  "Adult Nursing BSc (Hons)",                                     "Undergraduate", 3, "Nursing"),
    ("BSC-NURSMH","Mental Health Nursing BSc (Hons)",                             "Undergraduate", 3, "Nursing"),
    ("BSC-MIDW",  "Midwifery BSc (Hons)",                                         "Undergraduate", 3, "Nursing"),
    ("BSC-PARA",  "Paramedic Science BSc (Hons)",                                 "Undergraduate", 3, "Health"),
    ("BSC-ODP",   "Operating Department Practice BSc (Hons)",                     "Undergraduate", 3, "Health"),
    ("BSC-DIAB",  "Diabetes Nursing BSc (Hons)",                                  "Undergraduate", 3, "Nursing"),
    ("MSC-NURS",  "Nursing MSc",                                                  "Postgraduate",  1, "Nursing"),
    ("MSC-MIDW",  "Midwifery MSc",                                                "Postgraduate",  2, "Nursing"),
    # ── Psychology ───────────────────────────────────────────────────────────
    ("BSC-PSY",   "Psychology BSc (Hons)",                                        "Undergraduate", 3, "Psychology"),
    ("BSC-PSYC",  "Psychology (Counselling) BSc (Hons)",                          "Undergraduate", 3, "Psychology"),
    ("BSC-PSYDE", "Psychology (Developmental and Educational) BSc (Hons)",        "Undergraduate", 3, "Psychology"),
    ("BSC-PSYCR", "Psychology and Criminology BSc (Hons)",                        "Undergraduate", 3, "Psychology"),
    ("MSC-PSY",   "Psychology MSc",                                               "Postgraduate",  1, "Psychology"),
    ("MSC-FORPSY","Forensic Psychology MSc",                                      "Postgraduate",  1, "Psychology"),
    # ── Education ────────────────────────────────────────────────────────────
    ("BA-PRIMED", "Primary Education BA (Hons) with QTS",                         "Undergraduate", 3, "Education"),
    ("BA-EDST",   "Education Studies BA (Hons)",                                  "Undergraduate", 3, "Education"),
    ("BA-ECS",    "Early Childhood Studies BA (Hons)",                            "Undergraduate", 3, "Education"),
    ("BA-SEN",    "Special Educational Needs and Disability BA (Hons)",           "Undergraduate", 3, "Education"),
    ("PGCE-PRI",  "PGCE Primary",                                                 "Postgraduate",  1, "Education"),
    ("PGCE-SEC",  "PGCE Secondary",                                               "Postgraduate",  1, "Education"),
    ("MSC-EDST",  "Education Studies MSc",                                        "Postgraduate",  1, "Education"),
    # ── Social Work & Sociology ───────────────────────────────────────────────
    ("BA-SW",     "Social Work BA (Hons)",                                        "Undergraduate", 3, "Social Sciences"),
    ("BA-SOC",    "Sociology BA (Hons)",                                          "Undergraduate", 3, "Social Sciences"),
    ("BA-SOCSW",  "Sociology and Social Work BA (Hons)",                          "Undergraduate", 3, "Social Sciences"),
    ("MSC-SW",    "Social Work MSc",                                              "Postgraduate",  2, "Social Sciences"),
    # ── Journalism, Media & English ───────────────────────────────────────────
    ("BA-JOUR",   "Journalism BA (Hons)",                                         "Undergraduate", 3, "Media & English"),
    ("BA-MCOM",   "Media and Communication BA (Hons)",                            "Undergraduate", 3, "Media & English"),
    ("BA-ENG",    "English BA (Hons)",                                            "Undergraduate", 3, "Media & English"),
    ("BA-ENGCW",  "English and Creative Writing BA (Hons)",                       "Undergraduate", 3, "Media & English"),
    ("BA-HIST",   "History BA (Hons)",                                            "Undergraduate", 3, "Media & English"),
    ("BA-HISTPOL","History and Politics BA (Hons)",                               "Undergraduate", 3, "Media & English"),
    ("BA-THEO",   "Theology and Religious Studies BA (Hons)",                     "Undergraduate", 3, "Media & English"),
    ("MA-ENG",    "English MA",                                                   "Postgraduate",  1, "Media & English"),
    # ── Geography & Environment (additions) ─────────────────────────────────
    ("BSC-GEODES","Geography with Data Science BSc (Hons)",                       "Undergraduate", 3, "Geography"),
    ("MSC-ENV",   "Environmental Management MSc",                                 "Postgraduate",  1, "Geography"),
]

# (code, name, level, credits, description, semester)
MODULES = [
    # ── Computer Science Year 1 ──────────────────────────────────────────────
    ("CSY1020","Problem Solving and Programming",          1,20,"Introduction to computational thinking and programming fundamentals using Python.","Autumn"),
    ("CSY1030","Digital Footprints",                       1,20,"Explores the digital world, internet culture, social media impact, and digital citizenship.","Spring"),
    ("CSY1060","Mathematics for Computer Science",         1,20,"Core mathematical foundations: logic, set theory, number systems, algorithms, and discrete maths.","Autumn"),
    ("CSY1061","Computer Systems",                         1,20,"Number systems (binary, hexadecimal, decimal), 2's complement, IEEE 754 floating point, hardware architecture, and low-level programming fundamentals.","Autumn"),
    ("CSY1062","Computer Communications",                  1,20,"Networking fundamentals: OSI model, TCP/IP, protocols, and network security basics.","Spring"),
    ("CSY1063","Web Development",                          1,20,"HTML, CSS, JavaScript, and introductory back-end web development.","Spring"),
    ("CSY1064","Software Engineering Fundamentals",        1,20,"Software development lifecycle, requirements analysis, UML, and basic design patterns.","Autumn"),
    ("CSY1065","Databases Design and Development",         1,20,"Relational database design, SQL, normalisation, and data modelling.","Spring"),
    # ── Computer Science Year 2 ──────────────────────────────────────────────
    ("CSY2020","Object Oriented Programming",              2,20,"Advanced OOP concepts, design patterns, SOLID principles, and Java or Python development.","Autumn"),
    ("CSY2021","Data Structures and Algorithms",           2,20,"Arrays, linked lists, trees, graphs, sorting, searching, and algorithm complexity analysis.","Autumn"),
    ("CSY2022","Operating Systems",                        2,20,"Process management, scheduling, memory management, file systems, and concurrency.","Spring"),
    ("CSY2023","Software Testing",                         2,20,"Unit testing, integration testing, test-driven development, and quality assurance.","Spring"),
    ("CSY2030","Network Security",                         2,20,"Cryptography, firewalls, intrusion detection, VPNs, and ethical hacking fundamentals.","Autumn"),
    ("CSY2040","Artificial Intelligence",                  2,20,"Search algorithms, machine learning basics, neural networks, and AI applications.","Spring"),
    ("CSY2050","Human Computer Interaction",               2,20,"User-centred design, usability testing, prototyping, and interface evaluation.","Spring"),
    ("CSY2060","Professional Issues and Ethics in Computing",2,20,"IT law, data protection (GDPR), ethics, intellectual property, and professional codes.","Autumn"),
    ("CSY2070","Mobile Application Development",           2,20,"Android and iOS app development, React Native, UI design for mobile, and deployment.","Spring"),
    ("CSY2080","Relational Databases",                     2,20,"Relational database design, advanced SQL, stored procedures, transactions, and database administration using MySQL/PostgreSQL.","Spring"),
    ("CSY2081","Cloud Computing and Big Data",             2,20,"Cloud architectures (AWS/Azure/GCP), big data frameworks (Hadoop/Spark), serverless computing, containers (Docker/Kubernetes), and DevOps pipelines.","Spring"),
    ("CSY2082","Introduction to Artificial Intelligence",  2,20,"Core AI concepts: search algorithms, knowledge representation, machine learning fundamentals, neural networks, and practical AI application development.","Autumn"),
    ("CSY2087","Data Structures and Algorithms",           2,20,"Arrays, linked lists, trees, graphs, hash tables, sorting and searching algorithms, recursion, and algorithm complexity (Big-O analysis).","Autumn"),
    ("CSY2088","Group Project: Artificial Intelligence",   2,20,"Team-based AI application development. Real-world project using AI and ML with Agile methods.","Full Year"),
    ("CSY2089","Web Programming",                          2,20,"Full-stack web development: HTML5, CSS3, JavaScript, RESTful APIs, Flask/Django, databases, and deployment. Covers both front-end and back-end technologies with hands-on project work.","Autumn"),
    ("CSY2091","Data Science and Analytics",               2,20,"Data wrangling, exploratory data analysis, statistical modelling, visualisation (matplotlib/seaborn), and machine learning pipelines using Python and pandas.","Spring"),
    # ── Computer Science Year 3 ──────────────────────────────────────────────
    ("CSY3044","Design Innovation",                        3,20,"Advanced system design, innovation methodologies, and creative problem solving in tech.","Autumn"),
    ("CSY3058","Media Technology",                         3,20,"Digital media production, multimedia systems, and interactive media technologies.","Spring"),
    ("CSY3059","Modern Databases",                         3,20,"NoSQL, distributed databases, big data technologies, and database performance tuning.","Autumn"),
    ("CSY3062","Cybersecurity and Applied Cryptography",   3,20,"Advanced cryptographic protocols, penetration testing, security auditing, and forensics.","Autumn"),
    ("CSY3081","AI Concepts and Applications",             3,20,"Deep learning, NLP, computer vision, reinforcement learning, and AI ethics.","Spring"),
    ("CSY4022","Computing Project Dissertation",           3,40,"Final year independent research project: design, develop, and critically evaluate a computing solution.","Full Year"),
    # ── MSc Computing modules ─────────────────────────────────────────────────
    ("CSYM015","Intelligent Systems",                      5,20,"Advanced machine learning, knowledge representation, expert systems, and AI planning.","Autumn"),
    ("CSYM016","Distributed Systems",                      5,20,"Distributed computing principles, middleware, fault tolerance, and consistency models.","Autumn"),
    ("CSYM017","Databases",                                5,20,"Advanced database design, query optimisation, transaction management, and data warehousing.","Autumn"),
    ("CSYM018","Media Techniques",                         5,20,"Digital signal processing, image analysis, video compression, and multimedia technologies.","Spring"),
    ("CSYM019","Internet Programming",                     5,20,"Advanced web technologies, APIs, microservices, security, and full-stack development.","Spring"),
    ("CSYM020","Internet Security",                        5,20,"Advanced network security, ethical hacking, incident response, and security management.","Spring"),
    ("CSYM021","Programming",                              5,20,"Advanced programming paradigms including functional, concurrent, and meta-programming.","Autumn"),
    ("CSYM023","Dissertation",                             5,60,"Masters-level independent research project in computing, resulting in a substantial technical report.","Full Year"),
    ("CSYM026","Software Engineering",                     5,20,"Advanced software development processes, architecture, quality, and project management.","Spring"),
    ("CSYM029","Computer Networks",                        5,20,"Advanced networking: SDN, network virtualisation, performance analysis, and emerging protocols.","Autumn"),
    ("CSYM031","Immersive Technologies",                   5,20,"Virtual and augmented reality development, 3D engines, spatial computing, and XR applications.","Spring"),
    # ── Games modules ───────────────────────────────────────────────────────
    ("CSY1070","Fundamentals of Animation",                1,20,"Principles of 2D and 3D animation, timing, movement, and digital tools for animation.","Autumn"),
    ("CSY1071","Narrative Development",                    1,20,"Storytelling theory, character development, world-building, and narrative structures for games.","Spring"),
    ("CSY1072","3D Animation",                             1,20,"3D modelling and animation using industry-standard tools. Rigging, skinning, and rendering.","Spring"),
    ("CSY1073","2D Animation",                             1,20,"Frame-by-frame and tween animation techniques, motion graphics, and digital art tools.","Autumn"),
    ("CSY1076","Drawing Fundamentals",                     1,20,"Traditional and digital drawing skills: anatomy, perspective, composition, and concept art.","Autumn"),
    ("CSY1077","Group Game Project: Fundamentals",         1,20,"Collaborative game development project covering pre-production, design documentation, and prototyping.","Spring"),
    ("CSY1078","Scripting for Games",                      1,20,"Game scripting in GML, Lua, and Python with focus on gameplay mechanics and event handling.","Spring"),
    ("CSY1079","Programming 2D Computer Games",            1,20,"2D game development using game engines, physics, collision, sprites, and AI behaviours.","Autumn"),
    ("CSY1080","Fundamentals of Programming",              1,20,"Core programming concepts using C# including variables, loops, functions, and OOP basics.","Autumn"),
    ("CSY1081","Programming for Game Engines",             1,20,"Intermediate C# programming for Unity and Unreal: scripting gameplay, AI, and engine APIs.","Spring"),
    ("CSY1085","2D Visualisation",                         1,20,"Digital visualisation techniques, motion graphics, infographic design, and visual storytelling.","Autumn"),
    ("CSY1086","3D Modelling for Animation",               1,20,"Polygonal modelling, UV mapping, texturing, and rendering for animated film production.","Spring"),
    ("CSY1090","2D Game Asset Production",                 1,20,"Creation of sprites, tilesets, icons, and 2D game assets using digital illustration tools.","Autumn"),
    ("CSY1091","3D Game Asset Production",                 1,20,"Hard surface and organic 3D modelling, PBR texturing, and optimisation for real-time games.","Spring"),
    ("CSY1092","3D Character Art",                         1,20,"Character modelling, sculpting, rigging, and skin weighting for game characters.","Spring"),
    ("CSY3073","Professional Game Industry Practice",      3,20,"Industry careers, freelancing, IP law, game publishing, and professional portfolio development.","Spring"),
    ("CSY3074","Group Game Project: Industry Practice",    3,20,"Advanced team game development project simulating professional studio workflows and pipelines.","Full Year"),
    ("CSY4026","Final Major Game Project",                 3,40,"Major final project: design and develop a complete game to industry-ready standard.","Full Year"),
    # ── Engineering ─────────────────────────────────────────────────────────
    ("ENG1004","Introduction to Engineering Design",       1,20,"Engineering design process, CAD tools, product development, and professional standards.","Autumn"),
    ("ENG1005","Electrical Principles",                    1,20,"DC and AC circuit theory, Ohm's Law, capacitors, inductors, and basic electronics.","Autumn"),
    ("ENG1006","Mechanical Principles",                    1,20,"Statics, dynamics, stress and strain, materials, and basic mechanical analysis.","Spring"),
    ("ENG1007","Materials Science",                        1,20,"Properties, selection, and testing of engineering materials including metals, polymers, and ceramics.","Spring"),
    ("ENG1047","Analytical Methods for Technology",        1,20,"Applied mathematics for engineers: algebra, calculus, statistics, and numerical methods.","Autumn"),
    ("ENG1048","Engineering Industry Practice",            1,20,"Professional engineering contexts, health and safety, sustainability, and workplace skills.","Spring"),
    ("ENG1049","Thermo-Fluid and Mechanical Principles",   1,20,"Thermodynamics, fluid mechanics, heat transfer, and energy conversion.","Spring"),
    ("ENG1050","Electrical and Electronic Principles",     1,20,"Electronic components, circuit design, sensors, actuators, and microcontrollers.","Autumn"),
    ("ENG1051","Mathematics for Engineers",                1,20,"Engineering mathematics: trigonometry, differential equations, matrices, and vector algebra.","Autumn"),
    ("ENG1070","Electronic Engineering Practice",          1,20,"Practical electronics: PCB design, soldering, oscilloscopes, signal measurement, and lab skills.","Spring"),
    ("ENG4004","Engineering Project",                      3,40,"Substantial final-year engineering project: design, build, test, and critically evaluate a solution.","Full Year"),
    # ── Life Sciences ────────────────────────────────────────────────────────
    ("SLS1013","Biochemistry and Cell Biology",            1,20,"Cell structure and function, metabolic pathways, enzymes, DNA replication, and protein synthesis.","Spring"),
    ("SLS1019","Introduction to Microbiology",             1,20,"Bacteria, viruses, fungi, and parasites; microbial growth, infection mechanisms, and antimicrobials.","Autumn"),
    ("SLS1020","Genetics and Molecular Biology",           1,20,"Mendelian genetics, gene expression, recombinant DNA technology, and genomics.","Autumn"),
    ("SLS1021","Fundamentals of Immunology",               1,20,"Innate and adaptive immunity, antibodies, vaccines, hypersensitivity, and autoimmunity.","Spring"),
    ("SLS1035","Anatomy and Physiology",                   1,20,"Human body systems: musculoskeletal, cardiovascular, respiratory, neurological, and endocrine.","Spring"),
    ("SLS1039","Biomedical Laboratory Practice",           1,20,"Laboratory techniques for biomedical science including haematology, histology, and biochemical assays.","Autumn"),
    ("SLS1050","Biochemical Skills",                       1,20,"Laboratory techniques: spectrophotometry, chromatography, electrophoresis, and data analysis.","Spring"),
    ("SLS1051","Foundations of Chemistry",                 1,20,"Atomic structure, chemical bonding, reactions, equilibria, and organic chemistry fundamentals.","Autumn"),
    ("SLS1005","Health and Society",                       1,20,"Social determinants of health, health inequalities, policy, and public health frameworks.","Autumn"),
    ("SLS1006","Introduction to Physiology",               1,20,"Foundations of human physiology: cell function, homeostasis, and major body systems.","Spring"),
    ("SLS1016","Concepts of Health",                       1,20,"Definitions of health and illness, models of health, and evidence-based practice foundations.","Autumn"),
    ("SLS1022","Global Health",                            1,20,"Global disease burden, international health organisations, and determinants of global health.","Spring"),
    # ── Sport ────────────────────────────────────────────────────────────────
    ("SPO1003","Physiological Function and Response",      1,20,"Exercise physiology: cardiovascular, respiratory, and muscular responses to physical activity.","Autumn"),
    ("SPO1008","Anatomy and Human Movement",               1,20,"Musculoskeletal anatomy, biomechanics, joint mechanics, and movement analysis.","Autumn"),
    ("SPO1012","Introduction to Fitness Training Methods", 1,20,"Training principles, FITT framework, energy systems, and exercise programme design.","Spring"),
    ("SPO1024","Introduction to Sport and Exercise Psychology",1,20,"Motivation, arousal, anxiety, confidence, goal setting, and mental skills in sport.","Spring"),
    ("SPO1034","Neuromusculoskeletal Injury, Illness, Disease and Assessment",1,20,"Assessment and management of musculoskeletal conditions in sport and clinical settings.","Autumn"),
    ("SPO1036","Manual Therapy for Neuromusculoskeletal Conditions",1,20,"Joint mobilisation, soft tissue techniques, and manual therapy principles for rehabilitation.","Spring"),
    ("SPO1039","How to be Successful at University",       1,20,"Academic study skills, referencing, time management, and professional development for sport students.","Autumn"),
    ("SPO1042","Sport Coaching Science",                   1,20,"Coaching theory, pedagogy, athlete development models, and reflective practice.","Spring"),
    ("SPO1050","Understanding Esports Media",              1,20,"Esports industry, streaming platforms, content creation, media rights, and digital fan engagement.","Autumn"),
    ("SPO1052","Ready Player One: Gameplay and Academic Skills",1,20,"Introduction to esports, game mechanics, academic literacy, and university study skills.","Autumn"),
    ("SPO1070","Professional and Academic Skills for Sport Rehabilitators",1,20,"Study skills, anatomy revision, professional ethics, and evidence-based practice in sport rehab.","Autumn"),
    ("SPO1071","Exercise Prescription for Injury Prevention",1,20,"Principles of exercise prescription, screening tools, and injury prevention programme design.","Spring"),
    ("SPO1072","Functional Anatomy and Physiology",        1,20,"Applied anatomy and physiology relevant to sport rehabilitation and injury management.","Autumn"),
    ("SPO1073","Screening and Testing for Injury Prevention",1,20,"Functional movement screening, fitness testing protocols, and baseline assessment tools.","Spring"),
    # ── Geography and Environment ─────────────────────────────────────────────
    ("GEO1006","Introducing Human Geographies",            1,20,"Population, urbanisation, migration, globalisation, geopolitics, and cultural geography.","Autumn"),
    ("GEO1013","Geographical Techniques",                  1,20,"Quantitative and qualitative research methods, GIS, fieldwork skills, and data visualisation.","Autumn"),
    ("GEO1020","Geographical Issues in the Majority Global South",1,20,"Development theory, poverty, inequality, colonialism, and sustainability in the Global South.","Spring"),
    ("GEO1107","The Physical Environment",                 1,20,"Geomorphology, climate systems, hydrology, soils, and Earth surface processes.","Spring"),
    ("ENV1002","Introduction to Ecology",                  1,20,"Ecosystems, biodiversity, food webs, ecological relationships, and conservation science.","Autumn"),
    ("ENV1127","Environmental Pollution",                  1,20,"Types of pollution, monitoring techniques, environmental impact assessment, and remediation.","Spring"),
    ("ENV1128","Lab and Field Skills",                     1,20,"Field surveying, data collection, environmental sampling techniques, and report writing.","Autumn"),
    # ── Arts & Creative ─────────────────────────────────────────────────────
    ("FSH1120","Creative Skills for Fashion",              1,60,"Studio-based design skills: pattern cutting, construction, draping, garment realisation, and portfolio work.","Full Year"),
    ("FSH1121","Exploring Creativity",                     1,40,"Research-led exploration of design concepts, trend analysis, and creative process development.","Full Year"),
    ("FSH1122","Fashion Branding and Communications",      1,20,"Brand identity, fashion media, visual communication, and digital marketing for fashion.","Autumn"),
    ("PHO1020","Content Production Skills",                1,20,"Photography fundamentals: exposure, composition, lighting, and post-production workflow.","Autumn"),
    ("PHO1021","Digital Imaging Skills",                   1,20,"Adobe Photoshop and Lightroom, image retouching, colour grading, and digital asset management.","Spring"),
    ("PHO1022","Engaging with a Client",                   1,20,"Professional photography practice: client briefs, quotations, contracts, and delivery.","Spring"),
    ("PHO1023","Presenting the Image",                     1,20,"Portfolio development, exhibition design, artist statements, and presenting work professionally.","Autumn"),
    ("ART1051","Traditions of Fine Art Practice",          1,60,"Historical and contemporary art movements, studio practice, and critical contextual studies.","Full Year"),
    ("MUS1141","Music Production Analysis",                1,20,"Critical analysis of recorded music: production techniques, mixing, mastering, and genre study.","Autumn"),
    ("MUS1142","Creative Music Production Techniques",     1,20,"DAW skills using Ableton and Logic, sound design, synthesis, sampling, and electronic music production.","Spring"),
    ("MUS1150","Computer Music Techniques",                1,20,"MIDI programming, audio processing, algorithmic composition, and computer-assisted composition.","Spring"),
    ("MUS1151","The Recording Studio",                     1,20,"Studio microphone technique, signal flow, mixing console operation, and recording practice.","Autumn"),
    ("MUS1152","Composition and Theory",                   1,20,"Harmony, counterpoint, form analysis, and practical composition for music students.","Spring"),
    ("MUS1153","Creating Popular Music",                   1,20,"Song writing, arrangement, production, and the commercial music industry.","Autumn"),
    ("MUS1154","Performance and Practical Musicianship",   1,20,"Live performance skills, ensemble playing, sight-reading, and instrumental or vocal development.","Spring"),
    # ── Performing Arts ─────────────────────────────────────────────────────
    ("ACT1020","Improvisation for Actors",                 1,20,"Physical and vocal improvisation, spontaneity, devising, and ensemble performance skills.","Autumn"),
    ("ACT1021","Vocal Technique for Actors",               1,20,"Voice production, resonance, articulation, accent work, and voice for stage and screen.","Autumn"),
    ("ACT1022","Movement Techniques for Actors",           1,20,"Physical theatre, Laban movement, stage combat basics, and embodied characterisation.","Spring"),
    ("ACT1023","Ensemble Voice and Body",                  1,20,"Collaborative ensemble performance combining voice, movement, and character work.","Spring"),
    ("ACT1024","The Actor and The Text on Screen",         1,20,"Screen acting techniques, camera awareness, audition skills, and film/TV performance analysis.","Autumn"),
    ("ACT1025","The Actor and The Text on Stage",          1,20,"Classical and contemporary text analysis, scene study, and stage performance craft.","Spring"),
    ("HMP1001","Make-up for Stage, Screen and In-between", 1,40,"Corrective, character, and fantasy make-up application for theatrical and screen contexts.","Full Year"),
    ("HMP1003","Hair for Stage, Screen and In-between",    1,40,"Historical and contemporary hairdressing techniques for stage, film, and television productions.","Full Year"),
    # ── New modules v17 (from real UON course pages — descriptions TBC) ─────
    # Fine Art
    ("ART1052","Possibilities in Fine Art Practice",          1,60,"","Full Year"),
    ("ART3018","Critical Study",                               3,20,"","Spring"),
    ("ART3019","Professional Practice and Employability",      3,20,"","Spring"),
    ("ART3029","Art and Criticality",                          3,20,"","Spring"),
    ("ART3030","Careers in the Arts",                          3,20,"","Spring"),
    ("ART4014","Practice Exhibition (Fine Art Painting and Drawing)",3,80,"","Full Year"),
    ("ART4015","Fine Art Exhibition",                          3,80,"","Full Year"),
    # Games extra
    ("CSY1082","Database Design for Computer Games",           1,20,"","Spring"),
    ("CSY1093","Material Development for Games",               1,20,"","Autumn"),
    ("CSY1094","Level Design Principles",                      1,20,"","Autumn"),
    ("CSY1095","3D Modelling for Gameplay Prototypes",         1,20,"","Spring"),
    ("CSY1096","User Interface Design for Games",              1,20,"","Spring"),
    ("CSY1097","Computer Games Architecture and Optimisation", 1,20,"","Spring"),
    ("CSY3076","Game Industry Report",                         3,20,"","Spring"),
    # MSc Computing extra
    ("CSYM024","Specification, Analysis and Design",           5,20,"","Autumn"),
    ("CSYM025","Visual Object Software",                       5,20,"","Spring"),
    ("CSYM027","Formal Methods for Software Construction",     5,20,"","Spring"),
    ("CSYM028","Modern Computer Architecture",                 5,20,"","Autumn"),
    ("CSYM030","Mobile Device Software Development",           5,20,"","Spring"),
    ("CSYM032","Modelling for Enterprise",                     5,20,"","Spring"),
    # Engineering extra
    ("ENG1021","Electronic Principles",                        1,20,"","Autumn"),
    ("ENG1024","Mathematics for Technology Prt 1",             1,20,"","Autumn"),
    ("ENG1035","Introduction to NDT",                          1,20,"","Autumn"),
    ("ENG1036","Material Properties",                          1,20,"","Autumn"),
    ("ENG1037","Technical Project",                            1,20,"","Spring"),
    ("ENG1038","Personal Development",                         1,20,"","Spring"),
    ("ENG3002","Computer Simulation and Modelling",            3,20,"","Autumn"),
    ("ENG3005","Lean Manufacturing and Quality Applications",  3,20,"","Spring"),
    ("ENG3010","Corrosion Analysis",                           3,20,"","Autumn"),
    ("ENG3012","Thermographic Project",                        3,20,"","Spring"),
    ("ENG3014","Vibration Monitoring and Analysis",            3,20,"","Spring"),
    ("ENG3017","Advanced Inspection Methods and Techniques",   3,20,"","Spring"),
    ("ENG3020","Advanced Electro-Mechanical System Design",    3,20,"","Autumn"),
    ("ENG3021","Machines and Mechanisms",                      3,20,"","Spring"),
    ("ENG4005","Technology Project",                           3,40,"","Full Year"),
    # MSc Engineering
    ("ENGM001","Mathematical Modelling",                       5,20,"","Autumn"),
    ("ENGM004","Computer-Aided Analysis and Visualisation of Mechanical Systems",5,20,"","Spring"),
    ("ENGM005","Individual Engineering Project",               5,60,"","Full Year"),
    ("ENGM009","Professional Practice for Technologists",      5,20,"","Autumn"),
    ("ENGM010","Product Design",                               5,20,"","Spring"),
    ("ENGM011","Digital Manufacturing",                        5,20,"","Spring"),
    ("ENVM072","Sustainable Manufacture",                      5,20,"","Spring"),
    # Environment extra
    ("ENV1129","Diversity of Life: Form and Function",         1,20,"","Spring"),
    # Fashion Year 2 & 3
    ("FSH2120","Fashion Event",                                2,20,"","Autumn"),
    ("FSH2122","Client Conceptual Experience",                 2,20,"","Spring"),
    ("FSH2126","Changemaker Mindsets",                         2,20,"","Autumn"),
    ("FSH2127","Define Specialism — Fashion, Textiles or Creative Communication",2,40,"","Full Year"),
    ("FSH2128","Materials",                                    2,20,"","Spring"),
    ("FSH3112","Advanced Design Communication",                3,20,"","Spring"),
    ("FSH3113","Visual Promotion",                             3,20,"","Spring"),
    ("FSH3116","Professional Promotional Website",             3,40,"","Autumn"),
    ("FSH3120","Digital Positioning",                          3,20,"","Autumn"),
    ("FSH3121","Creative Futures: Planning, Practice and Positioning",3,40,"","Full Year"),
    ("FSH4105","Final Creative Collection",                    3,60,"","Full Year"),
    # Geography extra
    ("GEO1108","Geohazards",                                   1,20,"","Spring"),
    ("GEO1110","A Sustainable Community",                      1,20,"","Spring"),
    # History (Health Sciences)
    ("HIS1023","Health and Healers: Histories of Disease and Disability",1,20,"","Autumn"),
    # Hair Make-Up extra
    ("HMP1005","Cosmetic Constitutions: The Critical Connection Between Hair, Make-up and Identity",1,20,"","Spring"),
    ("HMP1006","Introduction to Fantasy Transformation",       1,20,"","Spring"),
    # Music Year 2 & 3
    ("MUS1155","Professional Music Studies",                   1,20,"","Autumn"),
    ("MUS1156","Recording Techniques",                         1,20,"","Autumn"),
    ("MUS3125","Pop and the State",                            3,20,"","Autumn"),
    ("MUS3127","Music and Sound Design for Media",             3,20,"","Spring"),
    ("MUS3128","Performance 3",                                3,20,"","Spring"),
    ("MUS3130","Music Education",                              3,20,"","Spring"),
    ("MUS3135","The Philosophy of Music",                      3,20,"","Autumn"),
    ("MUS3140","Innovation in Music Production",               3,20,"","Autumn"),
    ("MUS3141","Sound Design and Music in the Games and Apps Industry",3,20,"","Spring"),
    ("MUS3142","Live Sound",                                   3,20,"","Spring"),
    ("MUS3143","Advanced Recording and Production: Client Demos",3,10,"","Autumn"),
    ("MUS3144","Advanced Recording and Production: Final Product",3,10,"","Spring"),
    ("MUS4121","Professional Project",                         3,40,"","Full Year"),
    ("MUS4125","Popular Music Dissertation",                   3,40,"","Full Year"),
    ("MUS4130","Production Project",                           3,40,"","Full Year"),
    # Nursing
    ("NUR3074","Developing Reflective Practice and Critical Thinking for Professional Growth",3,20,"","Autumn"),
    ("NUR3075","Evidence Based Management of Complex Health Conditions",3,20,"","Spring"),
    ("NUR3076","Transforming Professional Healthcare Practice through Evidence-Based Approaches",3,20,"","Spring"),
    ("NURM078","Assessment and Management of Minor Injury",    5,20,"","Autumn"),
    ("NURM089","Assessment and Management of Minor Illness",   5,20,"","Spring"),
    ("NURM145","Advanced Assessment and Consultation Skills",  5,20,"","Autumn"),
    # Photography Year 2 & 3
    ("PHO1024","Skills for Specialist Workflows",              1,20,"","Spring"),
    ("PHO1025","Reading the Image",                            1,20,"","Autumn"),
    ("PHO3006","Professional Futures",                         3,20,"","Spring"),
    ("PHO3007","Project Foundations: Research and Concept",    3,40,"","Autumn"),
    ("PHO4002","Final Major Project",                          3,60,"","Full Year"),
    # Physiotherapy BSc
    ("PHY1001","Developing Core Professional Values",          1,20,"","Autumn"),
    ("PHY1002","Applied Functional Anatomy and Movement",      1,20,"","Autumn"),
    ("PHY1003","Exploring Population Health",                  1,20,"","Spring"),
    ("PHY1004","Neurological Practice",                        1,20,"","Spring"),
    ("PHY1005","Cardiorespiratory Practice",                   1,20,"","Autumn"),
    ("PHY1006","Neuromusculoskeletal Practice",                1,20,"","Spring"),
    ("PHY3001","Developing Professionalism and Collaborative Practice",3,10,"","Autumn"),
    ("PHY3002P","Foundations of Professional Practice",        3,10,"","Autumn"),
    ("PHY3003P","Development of Professional Practice",        3,10,"","Spring"),
    ("PHY3010P","Foundations of Professional Practice (MSc)",  5,10,"","Autumn"),
    ("PHY3011P","Practice Placement 2",                        5,10,"","Spring"),
    # Physiotherapy MSc
    ("PHYM001","Evidence-based Neurological Practice",         5,20,"","Autumn"),
    ("PHYM002","Evidence-based Cardiorespiratory Practice",    5,20,"","Spring"),
    ("PHYM003","Evidence-based Neuromusculoskeletal Practice", 5,20,"","Autumn"),
    ("PHYM004","Managing Complexity throughout the Lifespan",  5,10,"","Spring"),
    ("PHYM005","Enhancing Professionalism and Collaborative Practice",5,10,"","Spring"),
    # Psychology (Sport Science context — used by BSC-PSYSE)
    ("PSY1010","Introduction to Psychology (Sport)",           1,20,"Core psychology concepts applied to sport: motivation, cognition, personality, and psychological wellbeing.","Autumn"),
    ("PSY1006","Becoming a Psychologist",                      1,20,"Professional skills for psychology students: academic writing, ethics, research design, and career planning.","Spring"),
    # Life Sciences MSc (Molecular Bioscience)
    ("SLS1010","Introduction to Human Nutrition",              1,20,"","Spring"),
    ("SLSM011","Research Methods: Quantitative Statistical Analyses",5,20,"","Autumn"),
    ("SLSM012","Molecular Medicine",                           5,20,"","Autumn"),
    ("SLSM013","Molecular Bioscience Dissertation",            5,60,"","Full Year"),
    ("SLSM014","Genetics and Genomics",                        5,20,"","Spring"),
    ("SLSM015","Current Topics in Molecular Bioscience",       5,20,"","Spring"),
    ("SLSM016","Laboratory Practice and Professional Development",5,40,"","Full Year"),
    # Sport extra
    ("SPO1051","Doing Sport and Exercise Psychology in the Digital Age",1,20,"","Spring"),
    ("SPO1053","Esports Events Fundamentals",                  1,20,"","Spring"),
    ("SPO1054","Digital Esports Marketing",                    1,20,"","Autumn"),
    ("SPO1055","Esports Business Fundamentals",                1,20,"","Autumn"),
    ("SPO1038","Foundations of Sport and Physical Activity",   1,20,"Principles of sport science, physical activity promotion, health benefits of exercise, and sport development.","Autumn"),
    ("SPO1057","Introduction to Motor Learning and Skill Acquisition",1,20,"Motor control theories, practice structures, feedback, and skill acquisition in sport contexts.","Spring"),
    ("SPO1074","Introduction to Physical Education",           1,20,"PE curriculum, teaching strategies, inclusion, and the role of physical education in schools.","Autumn"),
    ("SPO1075","Sport Coaching Practice",                      1,20,"Coaching philosophies, session planning, athlete development, and reflective coaching practice.","Spring"),
    # Sport MRes
    ("SPOM047","Research Methodologies",                       5,20,"","Autumn"),
    ("SPOM048","Research Skills",                              5,40,"","Spring"),
    ("SPOM049","MRes Dissertation",                            5,120,"","Full Year"),

    # ── Business Management ───────────────────────────────────────────────────
    ("BUS1001","Business Environment",                         1,20,"Overview of the business environment: economic, political, legal, and social factors affecting organisations.","Autumn"),
    ("BUS1002","Principles of Management",                     1,20,"Core management theories, leadership styles, organisational behaviour, and motivation.","Autumn"),
    ("BUS1003","Marketing Fundamentals",                       1,20,"Marketing mix, consumer behaviour, market research, and digital marketing basics.","Spring"),
    ("BUS1004","Business Finance",                             1,20,"Financial statements, ratio analysis, budgeting, and fundamentals of business finance.","Spring"),
    ("BUS1005","Business Information Systems",                 1,20,"Role of IT in business, ERP, databases, and digital transformation.","Autumn"),
    ("BUS1006","Professional Development",                     1,20,"Academic and professional skills: communication, teamwork, employability, and career planning.","Spring"),
    ("BUS2001","Strategic Management",                         2,20,"Corporate strategy, competitive analysis, Porter's Five Forces, SWOT, and strategic decision making.","Autumn"),
    ("BUS2002","Operations Management",                        2,20,"Supply chain, process design, quality management, and lean operations.","Spring"),
    ("BUS2003","Human Resource Management",                    2,20,"Recruitment, performance management, employee relations, and HR strategy.","Autumn"),
    ("BUS2004","Entrepreneurship and Innovation",              2,20,"Business models, startup ecosystems, innovation management, and new venture creation.","Spring"),
    ("BUS2005","International Business",                       2,20,"Globalisation, international trade, cross-cultural management, and market entry strategies.","Autumn"),
    ("BUS2006","Business Research Methods",                    2,20,"Quantitative and qualitative research methods, data analysis, and academic writing for business.","Spring"),
    ("BUS3001","Business Strategy and Leadership",             3,20,"Advanced strategic thinking, leadership development, change management, and organisational design.","Autumn"),
    ("BUS3002","Dissertation",                                 3,40,"Independent research project on a chosen business topic.","Full Year"),
    ("BUS3003","Digital Business and E-Commerce",              3,20,"Digital transformation, e-commerce strategy, big data analytics, and platform economics.","Spring"),

    # ── Accounting & Finance ──────────────────────────────────────────────────
    ("ACC1001","Financial Accounting",                         1,20,"Double-entry bookkeeping, trial balance, income statements, and balance sheets.","Autumn"),
    ("ACC1002","Management Accounting",                        1,20,"Costing methods, budgeting, variance analysis, and management decision making.","Spring"),
    ("ACC1003","Business Economics",                           1,20,"Micro and macroeconomics applied to business decision making.","Autumn"),
    ("ACC1004","Quantitative Methods for Business",            1,20,"Statistical analysis, probability, regression, and Excel modelling for business.","Spring"),
    ("ACC2001","Financial Reporting",                          2,20,"Advanced financial reporting under IFRS, consolidation, and group accounts.","Autumn"),
    ("ACC2002","Taxation",                                     2,20,"UK personal and corporate taxation, VAT, and tax planning fundamentals.","Spring"),
    ("ACC2003","Audit and Assurance",                          2,20,"Audit standards, risk assessment, internal controls, and audit reporting.","Autumn"),
    ("ACC2004","Corporate Finance",                            2,20,"Capital structure, investment appraisal, risk and return, and dividend policy.","Spring"),
    ("ACC3001","Advanced Financial Reporting",                 3,20,"Complex IFRS standards, sustainability reporting, and advanced group accounts.","Autumn"),
    ("ACC3002","Strategic Business Reporting",                 3,20,"Integrated reporting, stakeholder analysis, and strategic performance measurement.","Spring"),
    ("ACC3003","Dissertation",                                 3,40,"Independent research project in accounting or finance.","Full Year"),

    # ── Law ───────────────────────────────────────────────────────────────────
    ("LAW1001","English Legal System",                         1,20,"Sources of law, court structure, legal personnel, and the English legal process.","Autumn"),
    ("LAW1002","Contract Law",                                 1,20,"Formation of contracts, terms, breach, remedies, and exclusion clauses.","Autumn"),
    ("LAW1003","Criminal Law",                                 1,20,"Elements of crime, actus reus, mens rea, defences, and major offences.","Spring"),
    ("LAW1004","Constitutional and Administrative Law",        1,20,"Constitutional principles, separation of powers, judicial review, and human rights.","Spring"),
    ("LAW1005","Legal Skills and Research",                    1,20,"Legal research, case analysis, statutory interpretation, and academic legal writing.","Autumn"),
    ("LAW2001","Tort Law",                                     2,20,"Negligence, occupiers' liability, defamation, nuisance, and product liability.","Autumn"),
    ("LAW2002","Land Law",                                     2,20,"Freehold and leasehold estates, easements, mortgages, and land registration.","Autumn"),
    ("LAW2003","Equity and Trusts",                            2,20,"Creation and administration of trusts, breach of trust, and equitable remedies.","Spring"),
    ("LAW2004","EU and International Law",                     2,20,"EU law sources and institutions, international treaties, and trade law post-Brexit.","Spring"),
    ("LAW2005","Employment Law",                               2,20,"Employment contracts, discrimination, dismissal, TUPE, and tribunal procedure.","Autumn"),
    ("LAW3001","Dissertation",                                 3,40,"Independent legal research project on a chosen area of law.","Full Year"),
    ("LAW3002","Commercial Law",                               3,20,"Sale of goods, agency, negotiable instruments, and commercial transactions.","Autumn"),
    ("LAW3003","Family Law",                                   3,20,"Marriage, divorce, financial remedies, child law, and domestic violence.","Spring"),

    # ── Criminology ───────────────────────────────────────────────────────────
    ("CRM1001","Introduction to Criminology",                  1,20,"Definitions of crime, criminal statistics, victimology, and criminological theory.","Autumn"),
    ("CRM1002","Criminal Justice System",                      1,20,"Police, courts, probation, prisons, and the criminal justice process in England and Wales.","Spring"),
    ("CRM1003","Social Research Methods",                      1,20,"Quantitative and qualitative research methods, ethics, and data analysis.","Spring"),
    ("CRM2001","Theories of Crime",                            2,20,"Classical, positivist, strain, labelling, critical, and feminist theories of crime.","Autumn"),
    ("CRM2002","Policing and Society",                         2,20,"Police powers, community policing, counter-terrorism, and policing ethics.","Autumn"),
    ("CRM2003","Youth Justice",                                2,20,"Youth offending, the youth justice system, restorative justice, and diversion.","Spring"),
    ("CRM2004","Cybercrime and Digital Forensics",             2,20,"Online fraud, hacking, dark web, digital evidence, and forensic investigation.","Spring"),
    ("CRM3001","Dissertation",                                 3,40,"Independent criminological research project.","Full Year"),
    ("CRM3002","Organised Crime and Terrorism",                3,20,"Drug trafficking, people smuggling, radicalisation, and counter-terrorism strategies.","Autumn"),

    # ── Psychology ────────────────────────────────────────────────────────────
    ("PSY1001","Introduction to Psychology",                   1,20,"Core areas: biological, cognitive, developmental, social, and individual differences.","Autumn"),
    ("PSY1002","Research Methods in Psychology",               1,20,"Experimental design, statistics, ethical principles, and APA reporting.","Spring"),
    ("PSY1003","Biological Psychology",                        1,20,"Neurons, brain structure, neurotransmitters, hormones, and behaviour.","Autumn"),
    ("PSY1004","Developmental Psychology",                     1,20,"Cognitive, social, and emotional development from infancy through adolescence.","Spring"),
    ("PSY2001","Cognitive Psychology",                         2,20,"Attention, memory, language, perception, thinking, and decision making.","Autumn"),
    ("PSY2002","Social Psychology",                            2,20,"Attitudes, persuasion, group dynamics, prejudice, and social influence.","Autumn"),
    ("PSY2003","Abnormal Psychology",                          2,20,"Classification, causes, and treatment of psychological disorders.","Spring"),
    ("PSY2004","Health Psychology",                            2,20,"Stress, illness behaviour, health promotion, and chronic disease management.","Spring"),
    ("PSY3001","Dissertation",                                 3,40,"Empirical research project on a psychological topic.","Full Year"),
    ("PSY3002","Forensic Psychology",                          3,20,"Criminal behaviour, offender profiling, eyewitness testimony, and treatment.","Autumn"),
    ("PSY3003","Counselling Psychology",                       3,20,"Person-centred, CBT, and psychodynamic approaches to counselling.","Spring"),

    # ── Nursing ───────────────────────────────────────────────────────────────
    ("NUR1001","Foundations of Nursing Practice",              1,20,"Nursing values, communication, patient assessment, and basic clinical skills.","Autumn"),
    ("NUR1002","Human Sciences for Nursing",                   1,20,"Anatomy, physiology, and pathophysiology relevant to nursing practice.","Autumn"),
    ("NUR1003","Person-Centred Care",                          1,20,"Therapeutic relationships, dignity, consent, and ethical principles in care.","Spring"),
    ("NUR1004","Evidence-Based Practice",                      1,20,"Appraising research, clinical guidelines, and applying evidence to practice.","Spring"),
    ("NUR2001","Adult Care: Acute and Long-Term Conditions",   2,20,"Assessment and management of patients with acute and chronic health conditions.","Autumn"),
    ("NUR2002","Mental Health and Wellbeing",                  2,20,"Mental health conditions, therapeutic interventions, and recovery-focused care.","Spring"),
    ("NUR2003","Medicines Management",                         2,20,"Pharmacology, drug calculations, safe administration, and clinical governance.","Autumn"),
    ("NUR2004","Leadership and Management in Nursing",         2,20,"Clinical leadership, delegation, team working, and quality improvement.","Spring"),
    ("NUR3001","Complex Care and Clinical Decision Making",    3,20,"Critical thinking, clinical judgment, and management of complex patients.","Autumn"),
    ("NUR3002","Professional Practice and Transition",         3,20,"Transition to NMC registration, professional accountability, and career development.","Spring"),
    ("NUR3003","Dissertation",                                 3,40,"Research-based project on a nursing or health-related topic.","Full Year"),

    # ── Education ─────────────────────────────────────────────────────────────
    ("EDU1001","Education in Society",                         1,20,"Historical, sociological, and policy perspectives on education in England.","Autumn"),
    ("EDU1002","Child Development and Learning",               1,20,"Cognitive, social, emotional, and language development in childhood.","Spring"),
    ("EDU1003","Curriculum and Assessment",                    1,20,"National Curriculum, assessment strategies, and differentiation.","Autumn"),
    ("EDU1004","Inclusive Education",                          1,20,"SEN, SEND Code of Practice, EAL, diversity, and inclusion strategies.","Spring"),
    ("EDU2001","Pedagogy and Learning Theories",               2,20,"Behaviourism, constructivism, Vygotsky, and evidence-based teaching approaches.","Autumn"),
    ("EDU2002","School Placement 1",                           2,40,"Supervised teaching practice in primary or secondary school.","Full Year"),
    ("EDU2003","Research Methods in Education",                2,20,"Qualitative and quantitative methods, action research, and ethical practice.","Spring"),
    ("EDU3001","School Placement 2",                           3,40,"Extended supervised teaching practice with increasing responsibility.","Full Year"),
    ("EDU3002","Dissertation",                                 3,40,"Independent research project on an educational theme.","Full Year"),

    # ── Social Work ───────────────────────────────────────────────────────────
    ("SWK1001","Introduction to Social Work",                  1,20,"History, values, and contemporary contexts of social work practice.","Autumn"),
    ("SWK1002","Human Development Across the Lifespan",        1,20,"Biological, psychological, and social development from birth to old age.","Spring"),
    ("SWK1003","Law for Social Work",                          1,20,"Key legislation: Children Act, Mental Health Act, Care Act, and safeguarding.","Autumn"),
    ("SWK1004","Communication and Engagement",                 1,20,"Interviewing skills, report writing, and communication with service users.","Spring"),
    ("SWK2001","Practice Placement 1",                         2,40,"Supervised social work practice in an approved agency (70 days).","Full Year"),
    ("SWK2002","Social Work Theory and Methods",               2,20,"Systems theory, task-centred practice, CBT, and narrative approaches.","Autumn"),
    ("SWK2003","Social Policy and Welfare",                    2,20,"UK welfare state, social inequality, poverty, and policy analysis.","Spring"),
    ("SWK3001","Practice Placement 2",                         3,40,"Advanced supervised practice placement (100 days).","Full Year"),
    ("SWK3002","Dissertation",                                 3,40,"Independent social work research project.","Full Year"),

    # ── Media, Journalism & English ───────────────────────────────────────────
    ("MED1001","Introduction to Journalism",                   1,20,"News values, media landscape, shorthand, and multiplatform journalism.","Autumn"),
    ("MED1002","Media and Society",                            1,20,"Media theories, representation, ownership, and audience studies.","Spring"),
    ("ENG1001","Introduction to Literature",                   1,20,"Reading and analysing prose, poetry, and drama across literary periods.","Autumn"),
    ("ENG1002","Introduction to Creative Writing",             1,20,"Techniques for fiction, poetry, and creative non-fiction.","Spring"),
    ("MED2001","Broadcast and Digital Journalism",             2,20,"Radio, TV, and online journalism: production, editing, and publication.","Autumn"),
    ("MED2002","Investigative Journalism",                     2,20,"FOI requests, source protection, data journalism, and investigative ethics.","Spring"),
    ("ENG2001","Contemporary Literature and Culture",          2,20,"Postmodern, postcolonial, and digital literature; cultural analysis.","Autumn"),
    ("ENG2002","Dissertation",                                 3,40,"Independent research project on a literary or creative writing topic.","Full Year"),
    # ── Marketing ─────────────────────────────────────────────────────────────
    ("MKT1001","Principles of Marketing",                      1,20,"Marketing concepts, the marketing mix, market segmentation, targeting, positioning, and consumer behaviour.","Autumn"),
    ("MKT1002","Digital Marketing Fundamentals",               1,20,"SEO, social media marketing, email campaigns, analytics, and content strategy.","Spring"),
    ("MKT1003","Consumer Behaviour",                           1,20,"Psychological, social, and cultural influences on consumer decision making.","Autumn"),
    ("MKT1004","Marketing Research",                           1,20,"Quantitative and qualitative research methods, questionnaire design, and data interpretation.","Spring"),
    ("MKT1005","Business Communication",                       1,20,"Professional writing, presentations, negotiations, and cross-cultural communication.","Autumn"),
    ("MKT2001","Brand Management",                             2,20,"Brand equity, positioning, brand architecture, and managing brands in global markets.","Autumn"),
    ("MKT2002","Integrated Marketing Communications",          2,20,"Advertising, PR, direct marketing, events, and coordinating multichannel campaigns.","Spring"),
    ("MKT2003","Digital Analytics and Insights",               2,20,"Google Analytics, data dashboards, KPIs, conversion optimisation, and performance reporting.","Autumn"),
    ("MKT2004","Marketing Strategy",                           2,20,"Competitive analysis, strategic marketing planning, market entry, and growth strategies.","Spring"),
    ("MKT3001","Global Marketing",                             3,20,"International marketing strategy, cultural adaptation, export planning, and global campaigns.","Autumn"),
    ("MKT3002","Dissertation",                                 3,40,"Independent marketing research project on a contemporary topic.","Full Year"),
    ("MKT3003","Digital Business Strategy",                    3,20,"E-commerce, platform economics, digital transformation, and data-driven decision making.","Spring"),
    # ── Nutrition and Lifestyle Medicine ──────────────────────────────────────
    ("NLM1001","Foundations of Nutrition",                     1,20,"Macronutrients, micronutrients, digestion, absorption, and dietary reference values.","Autumn"),
    ("NLM1002","Lifestyle and Health",                         1,20,"Physical activity, sleep, stress, and behavioural change in chronic disease prevention.","Spring"),
    ("NLM1003","Human Physiology for Nutrition",               1,20,"Body systems relevant to nutrition: metabolic regulation, endocrine function, and energy balance.","Autumn"),
    ("NLM1004","Research Skills in Nutrition",                 1,20,"Critical appraisal of nutrition research, evidence hierarchies, and academic writing.","Spring"),
    ("NLM2001","Clinical Nutrition",                           2,20,"Nutritional assessment, dietary analysis, and clinical dietetics in disease management.","Autumn"),
    ("NLM2002","Sports and Exercise Nutrition",                2,20,"Fuelling performance, hydration, supplements, and nutrition for training adaptation.","Spring"),
    ("NLM2003","Public Health Nutrition",                      2,20,"Population dietary patterns, food policy, food security, and health promotion.","Autumn"),
    ("NLM3001","Advanced Lifestyle Medicine",                  3,20,"Therapeutic lifestyle interventions for obesity, diabetes, cardiovascular disease, and mental health.","Autumn"),
    ("NLM3002","Dissertation",                                 3,40,"Independent research project in nutrition or lifestyle medicine.","Full Year"),
    # ── Pharmacology ──────────────────────────────────────────────────────────
    ("PHAR1001","Introduction to Pharmacology",                1,20,"Drug-receptor interactions, pharmacokinetics, pharmacodynamics, and drug development.","Autumn"),
    ("PHAR1002","Physiology for Pharmacology",                 1,20,"Cardiovascular, respiratory, and neurological physiology as a basis for drug action.","Autumn"),
    ("PHAR1003","Pharmacology Laboratory Skills",              1,20,"Bioassay techniques, data recording, statistical analysis, and scientific reporting.","Spring"),
    ("PHAR2001","Neuropharmacology",                           2,20,"Drug action in the CNS, psychopharmacology, anaesthetics, and analgesics.","Autumn"),
    ("PHAR2002","Cardiovascular Pharmacology",                 2,20,"Drugs for heart disease, hypertension, arrhythmias, and thrombosis.","Spring"),
    ("PHAR2003","Toxicology",                                  2,20,"Mechanisms of toxicity, drug overdose, environmental toxins, and forensic toxicology.","Autumn"),
    ("PHAR3001","Drug Discovery and Development",              3,20,"Drug targets, lead optimisation, clinical trials, regulatory affairs, and pharmacovigilance.","Autumn"),
    ("PHAR3002","Dissertation",                                3,40,"Independent research project in pharmacology or drug science.","Full Year"),
    # ── Paramedic Science ─────────────────────────────────────────────────────
    ("PARA1001","Introduction to Paramedic Practice",          1,20,"Role of the paramedic, professional standards, communication, patient assessment, and triage.","Autumn"),
    ("PARA1002","Anatomy and Physiology for Paramedics",       1,20,"Human body systems with clinical focus on emergency presentations.","Autumn"),
    ("PARA1003","Clinical Skills 1",                           1,20,"Basic life support, airway management, ECG interpretation, and essential clinical procedures.","Spring"),
    ("PARA1004","Pharmacology for Paramedics",                 1,20,"Drug classifications, routes of administration, drug calculations, and emergency medications.","Spring"),
    ("PARA2001","Emergency and Critical Care 1",               2,20,"Management of cardiac arrest, trauma, respiratory emergencies, and major incidents.","Autumn"),
    ("PARA2002","Clinical Practice Placement 1",               2,40,"Supervised ambulance-based practice placements.","Full Year"),
    ("PARA2003","Research and Evidence in Paramedic Practice", 2,20,"Critical appraisal, clinical guidelines, audit, and evidence-based practice.","Spring"),
    ("PARA3001","Emergency and Critical Care 2",               3,20,"Complex trauma, paediatric and obstetric emergencies, and specialist pathways.","Autumn"),
    ("PARA3002","Dissertation",                                3,40,"Independent research project related to pre-hospital care.","Full Year"),
    # ── Operating Department Practice ─────────────────────────────────────────
    ("ODP1001","Introduction to Perioperative Practice",       1,20,"The role of the ODP, surgical team, theatre environment, and perioperative patient care.","Autumn"),
    ("ODP1002","Anaesthetic Practice 1",                       1,20,"Anaesthetic equipment, monitoring, drug preparation, and supporting the anaesthetist.","Spring"),
    ("ODP1003","Surgical Practice 1",                          1,20,"Surgical instruments, scrubbing, gowning, gloving, and aseptic technique.","Autumn"),
    ("ODP1004","Sciences for Perioperative Practice",          1,20,"Anatomy, physiology, microbiology, and pharmacology relevant to the operating department.","Spring"),
    ("ODP2001","Anaesthetic Practice 2",                       2,20,"Regional anaesthesia, paediatric anaesthesia, and advanced airway management.","Autumn"),
    ("ODP2002","Clinical Placement",                           2,40,"Supervised practice across anaesthetics, scrub, and recovery within NHS theatres.","Full Year"),
    ("ODP2003","Recovery and Post-Anaesthesia Care",           2,20,"Post-operative assessment, pain management, PACU protocols, and discharge criteria.","Spring"),
    ("ODP3001","Advanced Perioperative Practice",              3,20,"Complex cases, emergency surgery, professional leadership, and service improvement.","Autumn"),
    ("ODP3002","Dissertation",                                 3,40,"Independent research project in perioperative practice.","Full Year"),
    # ── Graphic Design ────────────────────────────────────────────────────────
    ("GD1001","Graphic Design Fundamentals",                   1,20,"Typography, layout, colour theory, visual hierarchy, and design history.","Autumn"),
    ("GD1002","Digital Design Tools",                          1,20,"Adobe Illustrator, Photoshop, and InDesign for print and screen design.","Spring"),
    ("GD1003","Design Thinking and Research",                  1,20,"Design process, user research, ideation, prototyping, and design ethics.","Autumn"),
    ("GD1004","Visual Communication",                          1,20,"Semiotics, branding identity, poster design, and editorial design.","Spring"),
    ("GD2001","Branding and Identity Design",                  2,20,"Logo systems, brand guidelines, visual identity, and corporate communications.","Autumn"),
    ("GD2002","Motion Graphics and Interactive Design",        2,20,"After Effects, UI/UX basics, animation, and interactive media design.","Spring"),
    ("GD2003","Advertising and Campaigns",                     2,20,"Campaign strategy, art direction, copywriting, and multichannel creative execution.","Autumn"),
    ("GD3001","Design Studio Practice",                        3,20,"Client-facing live briefs, professional practice, portfolio development, and presentation.","Autumn"),
    ("GD3002","Dissertation",                                  3,40,"Independent research and major project in graphic design.","Full Year"),
    # ── Illustration ──────────────────────────────────────────────────────────
    ("ILL1001","Drawing and Visual Language",                  1,20,"Observational drawing, line, tone, mark-making, and developing a personal visual language.","Autumn"),
    ("ILL1002","Narrative and Sequential Illustration",        1,20,"Storytelling through images, character design, storyboarding, and picture books.","Spring"),
    ("ILL1003","Contextual Studies for Illustrators",          1,20,"History of illustration, contemporary practice, research skills, and critical writing.","Autumn"),
    ("ILL1004","Digital Illustration",                         1,20,"Procreate, Illustrator, and Photoshop for editorial, commercial, and self-initiated illustration.","Spring"),
    ("ILL2001","Professional Practice for Illustrators",       2,20,"Client briefs, licensing, self-promotion, social media portfolio, and the illustration industry.","Autumn"),
    ("ILL2002","Editorial and Publishing",                     2,20,"Magazine illustration, book covers, publishing workflows, and working with art directors.","Spring"),
    ("ILL3001","Major Project",                                3,80,"Self-directed major illustration project demonstrating professional practice and conceptual depth.","Full Year"),
    # ── Product Design ────────────────────────────────────────────────────────
    ("PD1001","Introduction to Product Design",                1,20,"Design process, user needs, sketching, model making, and materials selection.","Autumn"),
    ("PD1002","CAD and Digital Prototyping",                   1,20,"SolidWorks or Fusion 360, 3D printing, rendering, and product visualisation.","Spring"),
    ("PD1003","Materials, Manufacturing and Sustainability",   1,20,"Engineering materials, manufacturing processes, lifecycle analysis, and sustainable design.","Autumn"),
    ("PD1004","Design Research and Context",                   1,20,"User research, ethnography, design history, and contextual studies.","Spring"),
    ("PD2001","Design for Manufacture",                        2,20,"DFM principles, tooling, injection moulding, tolerances, and production costing.","Autumn"),
    ("PD2002","Interaction and UX Design",                     2,20,"Ergonomics, human factors, usability testing, and designing for user experience.","Spring"),
    ("PD3001","Major Design Project",                          3,80,"Comprehensive product design project from research through to prototyping and evaluation.","Full Year"),
    # ── Interior Architecture and Spatial Design ──────────────────────────────
    ("IASD1001","Introduction to Interior Architecture",       1,20,"History of interiors, space planning, scale and proportion, and design principles.","Autumn"),
    ("IASD1002","Drawing and Representation",                  1,20,"Technical drawing, perspective, CAD, and model making for interior design.","Spring"),
    ("IASD1003","Materials and Surfaces",                      1,20,"Interior materials, finishes, lighting, acoustics, and sustainable specification.","Autumn"),
    ("IASD1004","Studio Project 1",                            1,40,"Design-led studio project exploring spatial concepts and interior design briefs.","Full Year"),
    ("IASD2001","Architectural Precedent and Theory",          2,20,"Critical analysis of architectural and interior design theory, precedent studies, and discourse.","Autumn"),
    ("IASD2002","Studio Project 2",                            2,40,"Complex interior design project with client requirements, technical drawings, and presentations.","Full Year"),
    ("IASD3001","Professional Practice",                       3,20,"Building regulations, procurement, contracts, RIBA stages, and professional ethics.","Autumn"),
    ("IASD3002","Major Studio Project",                        3,80,"Substantial research-led interior architecture project for degree show.","Full Year"),
    # ── Fine Art (Year 2 & 3 additions) ───────────────────────────────────────
    ("ART2001","Developing Fine Art Practice",                 2,60,"Extended studio practice, critical reflection, peer learning, and emerging artistic identity.","Full Year"),
    ("ART3001","Major Studio Practice",                        3,80,"Research-led major studio project culminating in degree show exhibition.","Full Year"),
    ("ART3002","Professional Practice for Artists",            3,20,"Portfolio, artist CV, grant writing, gallery relationships, and sustaining a creative career.","Spring"),
]

# (course_code, module_code, year, compulsory)
COURSE_MODULES = [
    # Computer Science BSc
    ("BSC-CS","CSY1020",1,1), ("BSC-CS","CSY1060",1,1), ("BSC-CS","CSY1061",1,1),
    ("BSC-CS","CSY1062",1,1), ("BSC-CS","CSY1063",1,1), ("BSC-CS","CSY1064",1,1),
    ("BSC-CS","CSY1065",1,1),
    ("BSC-CS","CSY2020",2,1), ("BSC-CS","CSY2021",2,1), ("BSC-CS","CSY2022",2,1),
    ("BSC-CS","CSY2023",2,1), ("BSC-CS","CSY2060",2,1), ("BSC-CS","CSY2088",2,1),
    ("BSC-CS","CSY3059",3,1), ("BSC-CS","CSY3062",3,1), ("BSC-CS","CSY3081",3,1),
    ("BSC-CS","CSY4022",3,1),
    # Software Engineering BSc
    ("BSC-SE","CSY1020",1,1), ("BSC-SE","CSY1060",1,1), ("BSC-SE","CSY1061",1,1),
    ("BSC-SE","CSY1063",1,1), ("BSC-SE","CSY1064",1,1), ("BSC-SE","CSY1065",1,1),
    ("BSC-SE","CSY2020",2,1), ("BSC-SE","CSY2021",2,1), ("BSC-SE","CSY2023",2,1),
    ("BSC-SE","CSY2060",2,1), ("BSC-SE","CSY2088",2,1),
    ("BSC-SE","CSY3044",3,1), ("BSC-SE","CSY4022",3,1),
    # Web Dev & Cyber Security BSc
    ("BSC-WCS","CSY1020",1,1), ("BSC-WCS","CSY1062",1,1), ("BSC-WCS","CSY1063",1,1),
    ("BSC-WCS","CSY1064",1,1), ("BSC-WCS","CSY1065",1,1), ("BSC-WCS","CSY1030",1,1),
    ("BSC-WCS","CSY2030",2,1), ("BSC-WCS","CSY2081",2,1), ("BSC-WCS","CSY2088",2,1),
    ("BSC-WCS","CSY3062",3,1), ("BSC-WCS","CSY4022",3,1),
    # AI & Data Science BSc  (verified against NILE 25/26 — Alan Biju)
    ("BSC-AIDS","CSY1020",1,1), ("BSC-AIDS","CSY1060",1,1), ("BSC-AIDS","CSY1061",1,1),
    ("BSC-AIDS","CSY1062",1,1), ("BSC-AIDS","CSY1063",1,1), ("BSC-AIDS","CSY1064",1,1),
    ("BSC-AIDS","CSY2080",2,1), ("BSC-AIDS","CSY2081",2,1), ("BSC-AIDS","CSY2082",2,1),
    ("BSC-AIDS","CSY2087",2,1), ("BSC-AIDS","CSY2088",2,1), ("BSC-AIDS","CSY2089",2,1),
    ("BSC-AIDS","CSY3081",3,1), ("BSC-AIDS","CSY3059",3,0), ("BSC-AIDS","CSY4022",3,1),
    # Business Computing BSc
    ("BSC-BC","CSY1020",1,1), ("BSC-BC","CSY1030",1,1), ("BSC-BC","CSY1063",1,1),
    ("BSC-BC","CSY1065",1,1), ("BSC-BC","CSY2050",2,1), ("BSC-BC","CSY2088",2,1),
    ("BSC-BC","CSY4022",3,1),
    # MSc Computing
    ("MSC-COMP","CSYM015",1,1), ("MSC-COMP","CSYM016",1,1), ("MSC-COMP","CSYM017",1,1),
    ("MSC-COMP","CSYM019",1,1), ("MSC-COMP","CSYM021",1,1), ("MSC-COMP","CSYM023",1,1),
    # MSc Internet Technology and Security
    ("MSC-ITS","CSYM016",1,1), ("MSC-ITS","CSYM017",1,1), ("MSC-ITS","CSYM019",1,1),
    ("MSC-ITS","CSYM020",1,1), ("MSC-ITS","CSYM029",1,1), ("MSC-ITS","CSYM023",1,1),
    # MSc Software Engineering
    ("MSC-CSE","CSYM016",1,1), ("MSC-CSE","CSYM021",1,1), ("MSC-CSE","CSYM026",1,1),
    ("MSC-CSE","CSYM023",1,1),
    # Games Design BA
    ("BA-GDS","CSY1077",1,1), ("BA-GDS","CSY1078",1,1), ("BA-GDS","CSY1079",1,1),
    ("BA-GDS","CSY1080",1,1), ("BA-GDS","CSY1081",1,1),
    ("BA-GDS","CSY3073",3,1), ("BA-GDS","CSY3074",3,1), ("BA-GDS","CSY4026",3,1),
    # Games Programming BSc
    ("BSC-GPROG","CSY1078",1,1), ("BSC-GPROG","CSY1079",1,1), ("BSC-GPROG","CSY1080",1,1),
    ("BSC-GPROG","CSY1081",1,1), ("BSC-GPROG","CSY1060",1,1),
    ("BSC-GPROG","CSY3074",3,1), ("BSC-GPROG","CSY4026",3,1),
    # Animation BA
    ("BA-ANIM","CSY1070",1,1), ("BA-ANIM","CSY1071",1,1), ("BA-ANIM","CSY1072",1,1),
    ("BA-ANIM","CSY1073",1,1), ("BA-ANIM","CSY1085",1,1), ("BA-ANIM","CSY1086",1,1),
    # Games Art BA
    ("BA-GART","CSY1076",1,1), ("BA-GART","CSY1085",1,1), ("BA-GART","CSY1090",1,1),
    ("BA-GART","CSY1091",1,1), ("BA-GART","CSY1092",1,1),
    # Esports BSc
    ("BSC-ESP","SPO1050",1,1), ("BSC-ESP","SPO1052",1,1), ("BSC-ESP","SPO1039",1,1),
    # Engineering BSc
    ("BSC-ENG","ENG1004",1,1), ("BSC-ENG","ENG1005",1,1), ("BSC-ENG","ENG1006",1,1),
    ("BSC-ENG","ENG1007",1,1), ("BSC-ENG","ENG1047",1,1), ("BSC-ENG","ENG1048",1,1),
    ("BSC-ENG","ENG4004",3,1),
    # Electronics and Computer Engineering BEng
    ("BENG-ECE","ENG1004",1,1), ("BENG-ECE","ENG1005",1,1), ("BENG-ECE","ENG1050",1,1),
    ("BENG-ECE","ENG1051",1,1), ("BENG-ECE","ENG1070",1,1), ("BENG-ECE","ENG4004",3,1),
    # Mechanical Engineering BEng
    ("BENG-MECH","ENG1004",1,1), ("BENG-MECH","ENG1006",1,1), ("BENG-MECH","ENG1007",1,1),
    ("BENG-MECH","ENG1049",1,1), ("BENG-MECH","ENG1051",1,1), ("BENG-MECH","ENG4004",3,1),
    # Biochemistry BSc
    ("BSC-BIOC","SLS1013",1,1), ("BSC-BIOC","SLS1019",1,1), ("BSC-BIOC","SLS1020",1,1),
    ("BSC-BIOC","SLS1050",1,1), ("BSC-BIOC","SLS1051",1,1),
    # Biomedical Science BSc
    ("BSC-BMED","SLS1013",1,1), ("BSC-BMED","SLS1019",1,1), ("BSC-BMED","SLS1020",1,1),
    ("BSC-BMED","SLS1021",1,1), ("BSC-BMED","SLS1035",1,1), ("BSC-BMED","SLS1039",1,0),
    # Health Sciences BSc
    ("BSC-HLTH","SLS1005",1,1), ("BSC-HLTH","SLS1006",1,1), ("BSC-HLTH","SLS1016",1,1),
    ("BSC-HLTH","SLS1022",1,1), ("BSC-HLTH","SLS1035",1,1),
    # Sport and Exercise Science BSc
    ("BSC-SES","SPO1003",1,1), ("BSC-SES","SPO1008",1,1), ("BSC-SES","SPO1012",1,1),
    ("BSC-SES","SPO1024",1,1), ("BSC-SES","SPO1039",1,1),
    # Sport Coaching BSc
    ("BSC-SPCO","SPO1042",1,1), ("BSC-SPCO","SPO1008",1,1), ("BSC-SPCO","SPO1012",1,1),
    ("BSC-SPCO","SPO1039",1,1),
    # Sport Rehabilitation BSc
    ("BSC-SREH","SPO1034",1,1), ("BSC-SREH","SPO1036",1,0), ("BSC-SREH","SPO1070",1,1),
    ("BSC-SREH","SPO1071",1,1), ("BSC-SREH","SPO1072",1,1), ("BSC-SREH","SPO1073",1,1),
    # Geography BSc
    ("BSC-GEO","GEO1006",1,1), ("BSC-GEO","GEO1013",1,1), ("BSC-GEO","GEO1107",1,1),
    ("BSC-GEO","GEO1020",1,0),
    # Environmental Science BSc
    ("BSC-ENV","ENV1002",1,1), ("BSC-ENV","ENV1127",1,1), ("BSC-ENV","ENV1128",1,1),
    ("BSC-ENV","GEO1107",1,0),
    # Fashion, Textiles and Footwear BA
    ("BA-FSH","FSH1120",1,1), ("BA-FSH","FSH1121",1,1), ("BA-FSH","FSH1122",1,1),
    # Photography BA
    ("BA-PHO","PHO1020",1,1), ("BA-PHO","PHO1021",1,1), ("BA-PHO","PHO1022",1,1),
    ("BA-PHO","PHO1023",1,1),
    # Fine Art BA
    ("BA-FA","ART1051",1,1),
    # Music Production BA
    ("BA-MPROD","MUS1141",1,1), ("BA-MPROD","MUS1142",1,1), ("BA-MPROD","MUS1150",1,1),
    ("BA-MPROD","MUS1151",1,1),
    # Popular Music BA
    ("BA-PMUS","MUS1151",1,1), ("BA-PMUS","MUS1152",1,0), ("BA-PMUS","MUS1153",1,1),
    ("BA-PMUS","MUS1154",1,1),
    # Acting BA
    ("BA-ACT","ACT1020",1,1), ("BA-ACT","ACT1021",1,1), ("BA-ACT","ACT1022",1,1),
    ("BA-ACT","ACT1023",1,0), ("BA-ACT","ACT1024",1,0), ("BA-ACT","ACT1025",1,1),
    # Hair Make-Up BA
    ("BA-HMP","HMP1001",1,1), ("BA-HMP","HMP1003",1,1),
    # ── New course-module links (v17) ────────────────────────────────────────
    # Biological Sciences BSc
    ("BSC-BIOL","ENV1002",1,1), ("BSC-BIOL","ENV1128",1,1), ("BSC-BIOL","ENV1129",1,1),
    ("BSC-BIOL","SLS1013",1,1), ("BSC-BIOL","SLS1019",1,1), ("BSC-BIOL","SLS1020",1,1),
    # Health Sciences BSc — updated
    ("BSC-HLTH","HIS1023",1,1), ("BSC-HLTH","SLS1010",1,0),
    # Biochemistry BSc — already has SLS entries, add any missing
    # Physiotherapy BSc
    ("BSC-PHYSIO","PHY1001",1,1), ("BSC-PHYSIO","PHY1002",1,1), ("BSC-PHYSIO","PHY1003",1,1),
    ("BSC-PHYSIO","PHY1004",1,1), ("BSC-PHYSIO","PHY1005",1,1), ("BSC-PHYSIO","PHY1006",1,1),
    ("BSC-PHYSIO","PHY3001",3,1), ("BSC-PHYSIO","PHY3002P",3,1), ("BSC-PHYSIO","PHY3003P",3,1),
    # Physiotherapy MSc
    ("MSC-PHYSIO","PHYM001",1,1), ("MSC-PHYSIO","PHYM002",1,1), ("MSC-PHYSIO","PHYM003",1,1),
    ("MSC-PHYSIO","PHYM004",1,1), ("MSC-PHYSIO","PHYM005",1,1),
    ("MSC-PHYSIO","PHY3010P",1,1), ("MSC-PHYSIO","PHY3011P",1,1),
    # Molecular Medicine MSc
    ("MSC-MOLM","SLSM011",1,1), ("MSC-MOLM","SLSM012",1,1), ("MSC-MOLM","SLSM013",1,1),
    ("MSC-MOLM","SLSM014",1,1), ("MSC-MOLM","SLSM015",1,1), ("MSC-MOLM","SLSM016",1,1),
    # Sport MRes
    ("MSC-SPORT","SPOM047",1,1), ("MSC-SPORT","SPOM048",1,1), ("MSC-SPORT","SPOM049",1,1),
    # Esports BSc — updated
    ("BSC-ESP","SPO1051",1,1), ("BSC-ESP","SPO1053",1,1), ("BSC-ESP","SPO1054",1,1),
    ("BSC-ESP","SPO1055",1,1),
    # Physical Education and Sport BA
    ("BA-PESE","SPO1057",1,1), ("BA-PESE","SPO1074",1,1), ("BA-PESE","SPO1038",1,1),
    # Psychological Science of Sport BSc
    ("BSC-PSYSE","PSY1010",1,1), ("BSC-PSYSE","PSY1006",1,1),
    ("BSC-PSYSE","SPO1051",1,1), ("BSC-PSYSE","SPO1057",1,1),
    # Sport Coaching BSc — extra
    ("BSC-SPCO","SPO1038",1,1), ("BSC-SPCO","SPO1057",1,1), ("BSC-SPCO","SPO1075",1,1),
    # Sport and Exercise Science BSc — extra
    ("BSC-SES","SLS1010",1,0),
    # Geography BSc — extra
    ("BSC-GEO","GEO1108",1,0), ("BSC-GEO","GEO1110",1,0),
    # Environmental Science BSc — extra
    ("BSC-ENV","GEO1108",1,0), ("BSC-ENV","GEO1110",1,0), ("BSC-ENV","ENV1129",1,1),
    # Games Art BA — extra
    ("BA-GART","CSY1093",1,1),
    # Games Design BA — extra
    ("BA-GDS","CSY1094",1,1), ("BA-GDS","CSY1095",1,1), ("BA-GDS","CSY1096",1,1),
    # Games Programming BSc — extra
    ("BSC-GPROG","CSY1082",1,1), ("BSC-GPROG","CSY1097",1,1),
    # Hair Make-Up BA — extra Year 1
    ("BA-HMP","HMP1005",1,1), ("BA-HMP","HMP1006",1,1),
    # Fashion BA — Year 2 & 3
    ("BA-FSH","FSH2120",2,1), ("BA-FSH","FSH2122",2,1), ("BA-FSH","FSH2126",2,1),
    ("BA-FSH","FSH2127",2,1), ("BA-FSH","FSH2128",2,1),
    ("BA-FSH","FSH3112",3,1), ("BA-FSH","FSH3113",3,1), ("BA-FSH","FSH3116",3,1),
    ("BA-FSH","FSH3121",3,1),
    # Fashion Top-Up BA
    ("BA-FSH-TU","FSH3120",3,1), ("BA-FSH-TU","FSH3121",3,1), ("BA-FSH-TU","FSH4105",3,1),
    # Fine Art BA — extra
    ("BA-FA","ART1052",1,1),
    # Fine Art Top-Up BA
    ("BA-FA-TU","ART3029",3,1), ("BA-FA-TU","ART3030",3,1), ("BA-FA-TU","ART4015",3,1),
    # Fine Art Painting and Drawing Top-Up BA
    ("BA-FAPD-TU","ART3018",3,1), ("BA-FAPD-TU","ART3019",3,1), ("BA-FAPD-TU","ART4014",3,1),
    # Photography BA — extra
    ("BA-PHO","PHO1024",1,1), ("BA-PHO","PHO1025",1,1),
    ("BA-PHO","PHO3006",3,1), ("BA-PHO","PHO3007",3,1), ("BA-PHO","PHO4002",3,1),
    # Photography Top-Up BA
    ("BA-PHO-TU","PHO3006",3,1), ("BA-PHO-TU","PHO3007",3,1), ("BA-PHO-TU","PHO4002",3,1),
    # Music Production BA — extra
    ("BA-MPROD","MUS1155",1,1), ("BA-MPROD","MUS1156",1,1),
    ("BA-MPROD","MUS3140",3,1), ("BA-MPROD","MUS3141",3,1), ("BA-MPROD","MUS3142",3,1),
    ("BA-MPROD","MUS3143",3,1), ("BA-MPROD","MUS3144",3,1), ("BA-MPROD","MUS4130",3,1),
    # Music Production Top-Up BA
    ("BA-MPROD-TU","MUS3127",3,1), ("BA-MPROD-TU","MUS3130",3,1), ("BA-MPROD-TU","MUS3140",3,1),
    ("BA-MPROD-TU","MUS3141",3,1), ("BA-MPROD-TU","MUS3142",3,1), ("BA-MPROD-TU","MUS3143",3,1),
    ("BA-MPROD-TU","MUS3144",3,1), ("BA-MPROD-TU","MUS4130",3,1),
    # Popular Music BA — extra
    ("BA-PMUS","MUS1155",1,1),
    ("BA-PMUS","MUS3125",3,1), ("BA-PMUS","MUS3127",3,0), ("BA-PMUS","MUS3128",3,0),
    ("BA-PMUS","MUS3135",3,0), ("BA-PMUS","MUS3143",3,0), ("BA-PMUS","MUS3144",3,0),
    ("BA-PMUS","MUS4121",3,1), ("BA-PMUS","MUS4125",3,0),
    # Popular Music Top-Up BA
    ("BA-PMUS-TU","MUS3125",3,1), ("BA-PMUS-TU","MUS3127",3,0), ("BA-PMUS-TU","MUS3128",3,0),
    ("BA-PMUS-TU","MUS3130",3,0), ("BA-PMUS-TU","MUS3135",3,0), ("BA-PMUS-TU","MUS3143",3,0),
    ("BA-PMUS-TU","MUS3144",3,0), ("BA-PMUS-TU","MUS4121",3,1), ("BA-PMUS-TU","MUS4125",3,0),
    # Engineering BSc Top-Up
    ("BSC-ENG-TU","ENG3002",3,1), ("BSC-ENG-TU","ENG3005",3,1), ("BSC-ENG-TU","ENG3020",3,1),
    ("BSC-ENG-TU","ENG3021",3,1), ("BSC-ENG-TU","ENG4004",3,1), ("BSC-ENG-TU","ENG4005",3,1),
    # NDT Top-Up BSc
    ("BSC-NDT","ENG1021",1,1), ("BSC-NDT","ENG1024",1,1), ("BSC-NDT","ENG1035",1,1),
    ("BSC-NDT","ENG1036",1,1), ("BSC-NDT","ENG1037",1,1), ("BSC-NDT","ENG1038",1,1),
    ("BSC-NDT","ENG3010",3,1), ("BSC-NDT","ENG3012",3,1), ("BSC-NDT","ENG3014",3,1),
    ("BSC-NDT","ENG3017",3,1), ("BSC-NDT","ENG4005",3,1),
    # Advanced Design and Manufacturing MSc
    ("MSC-ADM","ENGM001",1,1), ("MSC-ADM","ENGM004",1,1), ("MSC-ADM","ENGM005",1,1),
    ("MSC-ADM","ENGM009",1,1), ("MSC-ADM","ENGM010",1,1), ("MSC-ADM","ENGM011",1,1),
    ("MSC-ADM","ENVM072",1,0),
    # Professional Health Studies Top-Up
    ("BSC-PHS","NUR3074",3,1), ("BSC-PHS","NUR3075",3,1), ("BSC-PHS","NUR3076",3,1),
    # Computer Science Top-Up BSc (extra Year 3)
    ("BSC-CS-TU","CSY3058",3,1), ("BSC-CS-TU","CSY3059",3,1), ("BSC-CS-TU","CSY3062",3,1),
    ("BSC-CS-TU","CSY3081",3,1), ("BSC-CS-TU","CSY4022",3,1),
    # Games Design Top-Up BA
    ("BA-GDS-TU","CSY3044",3,1), ("BA-GDS-TU","CSY3073",3,1), ("BA-GDS-TU","CSY3074",3,1),
    ("BA-GDS-TU","CSY3076",3,1), ("BA-GDS-TU","CSY4026",3,1),
    # MSc Computing variants — full module lists from file
    ("MSC-COMP","CSYM024",1,0), ("MSC-COMP","CSYM025",1,0), ("MSC-COMP","CSYM027",1,0),
    ("MSC-COMP","CSYM028",1,0), ("MSC-COMP","CSYM030",1,0), ("MSC-COMP","CSYM032",1,0),
    ("MSC-CNE","CSYM015",1,1), ("MSC-CNE","CSYM016",1,1), ("MSC-CNE","CSYM017",1,1),
    ("MSC-CNE","CSYM018",1,0), ("MSC-CNE","CSYM019",1,1), ("MSC-CNE","CSYM020",1,1),
    ("MSC-CNE","CSYM021",1,0), ("MSC-CNE","CSYM023",1,1), ("MSC-CNE","CSYM025",1,0),
    ("MSC-CNE","CSYM028",1,0), ("MSC-CNE","CSYM029",1,1), ("MSC-CNE","CSYM030",1,0),
    ("MSC-ITS","CSYM024",1,0), ("MSC-ITS","CSYM025",1,0), ("MSC-ITS","CSYM027",1,0),
    ("MSC-ITS","CSYM028",1,0), ("MSC-ITS","CSYM030",1,0), ("MSC-ITS","CSYM032",1,0),
    ("MSC-CSE","CSYM015",1,1), ("MSC-CSE","CSYM017",1,0), ("MSC-CSE","CSYM018",1,0),
    ("MSC-CSE","CSYM019",1,0), ("MSC-CSE","CSYM020",1,0), ("MSC-CSE","CSYM024",1,0),
    ("MSC-CSE","CSYM025",1,0), ("MSC-CSE","CSYM027",1,0), ("MSC-CSE","CSYM028",1,0),
    ("MSC-CSE","CSYM030",1,0), ("MSC-CSE","CSYM031",1,0), ("MSC-CSE","CSYM032",1,0),
    # ── Business Management BA ────────────────────────────────────────────────
    ("BA-BM","BUS1001",1,1), ("BA-BM","BUS1002",1,1), ("BA-BM","BUS1003",1,1),
    ("BA-BM","BUS1004",1,1), ("BA-BM","BUS1005",1,1), ("BA-BM","BUS1006",1,1),
    ("BA-BM","BUS2001",2,1), ("BA-BM","BUS2002",2,1), ("BA-BM","BUS2003",2,1),
    ("BA-BM","BUS2004",2,1), ("BA-BM","BUS2005",2,1), ("BA-BM","BUS2006",2,1),
    ("BA-BM","BUS3001",3,1), ("BA-BM","BUS3002",3,1), ("BA-BM","BUS3003",3,0),
    # Accounting and Finance BSc
    ("BSC-AF","ACC1001",1,1), ("BSC-AF","ACC1002",1,1), ("BSC-AF","ACC1003",1,1),
    ("BSC-AF","ACC1004",1,1), ("BSC-AF","BUS1006",1,1),
    ("BSC-AF","ACC2001",2,1), ("BSC-AF","ACC2002",2,1), ("BSC-AF","ACC2003",2,1),
    ("BSC-AF","ACC2004",2,1), ("BSC-AF","BUS2006",2,1),
    ("BSC-AF","ACC3001",3,1), ("BSC-AF","ACC3002",3,1), ("BSC-AF","ACC3003",3,1),
    # Finance BSc
    ("BSC-FIN","ACC1001",1,1), ("BSC-FIN","ACC1003",1,1), ("BSC-FIN","ACC1004",1,1),
    ("BSC-FIN","BUS1004",1,1), ("BSC-FIN","BUS1006",1,1),
    ("BSC-FIN","ACC2004",2,1), ("BSC-FIN","BUS2001",2,1), ("BSC-FIN","BUS2006",2,1),
    ("BSC-FIN","ACC3001",3,1), ("BSC-FIN","BUS3002",3,1),
    # Human Resource Management BA
    ("BA-HRM","BUS1001",1,1), ("BA-HRM","BUS1002",1,1), ("BA-HRM","BUS1003",1,1),
    ("BA-HRM","BUS1006",1,1),
    ("BA-HRM","BUS2001",2,1), ("BA-HRM","BUS2003",2,1), ("BA-HRM","BUS2005",2,0),
    ("BA-HRM","BUS2006",2,1),
    ("BA-HRM","BUS3001",3,1), ("BA-HRM","BUS3002",3,1),
    # International Business BA
    ("BA-IB","BUS1001",1,1), ("BA-IB","BUS1002",1,1), ("BA-IB","BUS1005",1,1),
    ("BA-IB","BUS1006",1,1),
    ("BA-IB","BUS2001",2,1), ("BA-IB","BUS2005",2,1), ("BA-IB","BUS2006",2,1),
    ("BA-IB","BUS3001",3,1), ("BA-IB","BUS3002",3,1),
    # Entrepreneurship BA
    ("BA-ENT","BUS1001",1,1), ("BA-ENT","BUS1003",1,1), ("BA-ENT","BUS1004",1,1),
    ("BA-ENT","BUS1006",1,1),
    ("BA-ENT","BUS2001",2,1), ("BA-ENT","BUS2004",2,1), ("BA-ENT","BUS2006",2,1),
    ("BA-ENT","BUS3001",3,1), ("BA-ENT","BUS3002",3,1),
    # Business Management Top-Up BA
    ("BA-BM-TU","BUS3001",3,1), ("BA-BM-TU","BUS3002",3,1), ("BA-BM-TU","BUS3003",3,1),
    # Business Management MSc
    ("MSC-BM","BUS2001",1,1), ("MSC-BM","BUS2005",1,1), ("MSC-BM","BUS3001",1,1),
    ("MSC-BM","BUS3002",1,1), ("MSC-BM","BUS3003",1,0),
    # Human Resource Management MSc
    ("MSC-HRM","BUS2003",1,1), ("MSC-HRM","BUS3001",1,1), ("MSC-HRM","BUS3002",1,1),
    # MBA
    ("MBA","BUS2001",1,1), ("MBA","BUS2002",1,1), ("MBA","BUS2003",1,1),
    ("MBA","BUS2004",1,1), ("MBA","BUS2005",1,1), ("MBA","BUS3001",1,1),
    ("MBA","BUS3002",1,1), ("MBA","BUS3003",1,0),
    # ── Law LLB ───────────────────────────────────────────────────────────────
    ("LLB-LAW","LAW1001",1,1), ("LLB-LAW","LAW1002",1,1), ("LLB-LAW","LAW1003",1,1),
    ("LLB-LAW","LAW1004",1,1), ("LLB-LAW","LAW1005",1,1),
    ("LLB-LAW","LAW2001",2,1), ("LLB-LAW","LAW2002",2,1), ("LLB-LAW","LAW2003",2,1),
    ("LLB-LAW","LAW2004",2,0), ("LLB-LAW","LAW2005",2,0),
    ("LLB-LAW","LAW3001",3,1), ("LLB-LAW","LAW3002",3,0), ("LLB-LAW","LAW3003",3,0),
    # Criminology BA
    ("BA-CRIM","CRM1001",1,1), ("BA-CRIM","CRM1002",1,1), ("BA-CRIM","CRM1003",1,1),
    ("BA-CRIM","CRM2001",2,1), ("BA-CRIM","CRM2002",2,1), ("BA-CRIM","CRM2003",2,0),
    ("BA-CRIM","CRM2004",2,0),
    ("BA-CRIM","CRM3001",3,1), ("BA-CRIM","CRM3002",3,0),
    # Criminology and Law BA
    ("BA-CRLAW","LAW1001",1,1), ("BA-CRLAW","LAW1002",1,1), ("BA-CRLAW","CRM1001",1,1),
    ("BA-CRLAW","CRM1002",1,1),
    ("BA-CRLAW","LAW2001",2,1), ("BA-CRLAW","CRM2001",2,1), ("BA-CRLAW","CRM2002",2,0),
    ("BA-CRLAW","LAW3001",3,1), ("BA-CRLAW","CRM3001",3,1),
    # Criminology and Sociology BA
    ("BA-CRIMSOC","CRM1001",1,1), ("BA-CRIMSOC","CRM1002",1,1), ("BA-CRIMSOC","CRM1003",1,1),
    ("BA-CRIMSOC","CRM2001",2,1), ("BA-CRIMSOC","CRM2003",2,0), ("BA-CRIMSOC","CRM2004",2,0),
    ("BA-CRIMSOC","CRM3001",3,1), ("BA-CRIMSOC","CRM3002",3,0),
    # Law LLM (postgrad — uses Year 2/3 law modules)
    ("LLM","LAW2001",1,1), ("LLM","LAW2002",1,1), ("LLM","LAW2003",1,1),
    ("LLM","LAW2005",1,0), ("LLM","LAW3001",1,1), ("LLM","LAW3002",1,0),
    # Criminology MSc (postgrad)
    ("MSC-CRIM","CRM2001",1,1), ("MSC-CRIM","CRM2004",1,0), ("MSC-CRIM","CRM3001",1,1),
    ("MSC-CRIM","CRM3002",1,0),
    # ── Adult Nursing BSc ─────────────────────────────────────────────────────
    ("BSC-NURS","NUR1001",1,1), ("BSC-NURS","NUR1002",1,1), ("BSC-NURS","NUR1003",1,1),
    ("BSC-NURS","NUR1004",1,1),
    ("BSC-NURS","NUR2001",2,1), ("BSC-NURS","NUR2002",2,1), ("BSC-NURS","NUR2003",2,1),
    ("BSC-NURS","NUR2004",2,1),
    ("BSC-NURS","NUR3001",3,1), ("BSC-NURS","NUR3002",3,1), ("BSC-NURS","NUR3003",3,1),
    # Mental Health Nursing BSc
    ("BSC-NURSMH","NUR1001",1,1), ("BSC-NURSMH","NUR1002",1,1), ("BSC-NURSMH","NUR1003",1,1),
    ("BSC-NURSMH","NUR1004",1,1),
    ("BSC-NURSMH","NUR2002",2,1), ("BSC-NURSMH","NUR2003",2,1), ("BSC-NURSMH","NUR2004",2,1),
    ("BSC-NURSMH","NUR3001",3,1), ("BSC-NURSMH","NUR3002",3,1), ("BSC-NURSMH","NUR3003",3,1),
    # Midwifery BSc
    ("BSC-MIDW","NUR1001",1,1), ("BSC-MIDW","NUR1002",1,1), ("BSC-MIDW","NUR1003",1,1),
    ("BSC-MIDW","NUR2001",2,1), ("BSC-MIDW","NUR2004",2,1),
    ("BSC-MIDW","NUR3001",3,1), ("BSC-MIDW","NUR3003",3,1),
    # Diabetes Nursing BSc
    ("BSC-DIAB","NUR1001",1,1), ("BSC-DIAB","NUR1002",1,1), ("BSC-DIAB","NUR1003",1,1),
    ("BSC-DIAB","NUR1004",1,1),
    ("BSC-DIAB","NUR2001",2,1), ("BSC-DIAB","NUR2003",2,1),
    ("BSC-DIAB","NUR3001",3,1), ("BSC-DIAB","NUR3003",3,1),
    # Nursing MSc (postgrad)
    ("MSC-NURS","NURM078",1,1), ("MSC-NURS","NURM089",1,1), ("MSC-NURS","NURM145",1,1),
    ("MSC-NURS","NUR3001",1,1),
    # Midwifery MSc (postgrad)
    ("MSC-MIDW","NUR2001",1,1), ("MSC-MIDW","NUR2003",1,1), ("MSC-MIDW","NUR2004",1,1),
    ("MSC-MIDW","NUR3001",2,1), ("MSC-MIDW","NUR3003",2,1),
    # ── Psychology BSc ────────────────────────────────────────────────────────
    ("BSC-PSY","PSY1001",1,1), ("BSC-PSY","PSY1002",1,1), ("BSC-PSY","PSY1003",1,1),
    ("BSC-PSY","PSY1004",1,1),
    ("BSC-PSY","PSY2001",2,1), ("BSC-PSY","PSY2002",2,1), ("BSC-PSY","PSY2003",2,1),
    ("BSC-PSY","PSY2004",2,1),
    ("BSC-PSY","PSY3001",3,1), ("BSC-PSY","PSY3002",3,0), ("BSC-PSY","PSY3003",3,0),
    # Psychology (Counselling) BSc
    ("BSC-PSYC","PSY1001",1,1), ("BSC-PSYC","PSY1002",1,1), ("BSC-PSYC","PSY1003",1,1),
    ("BSC-PSYC","PSY1004",1,1),
    ("BSC-PSYC","PSY2001",2,1), ("BSC-PSYC","PSY2003",2,1), ("BSC-PSYC","PSY2004",2,1),
    ("BSC-PSYC","PSY3001",3,1), ("BSC-PSYC","PSY3003",3,1),
    # Psychology (Developmental and Educational) BSc
    ("BSC-PSYDE","PSY1001",1,1), ("BSC-PSYDE","PSY1002",1,1), ("BSC-PSYDE","PSY1004",1,1),
    ("BSC-PSYDE","PSY2001",2,1), ("BSC-PSYDE","PSY2002",2,1), ("BSC-PSYDE","PSY2004",2,0),
    ("BSC-PSYDE","PSY3001",3,1), ("BSC-PSYDE","PSY3002",3,0),
    # Psychology and Criminology BSc
    ("BSC-PSYCR","PSY1001",1,1), ("BSC-PSYCR","PSY1002",1,1), ("BSC-PSYCR","CRM1001",1,1),
    ("BSC-PSYCR","PSY2001",2,1), ("BSC-PSYCR","PSY2003",2,1), ("BSC-PSYCR","CRM2001",2,1),
    ("BSC-PSYCR","PSY3001",3,1), ("BSC-PSYCR","CRM3001",3,1),
    # Psychology MSc (postgrad)
    ("MSC-PSY","PSY2001",1,1), ("MSC-PSY","PSY2003",1,1), ("MSC-PSY","PSY3001",1,1),
    ("MSC-PSY","PSY3002",1,0), ("MSC-PSY","PSY3003",1,0),
    # Forensic Psychology MSc (postgrad)
    ("MSC-FORPSY","PSY3001",1,1), ("MSC-FORPSY","PSY3002",1,1),
    ("MSC-FORPSY","CRM2001",1,1), ("MSC-FORPSY","CRM3001",1,1), ("MSC-FORPSY","CRM3002",1,0),
    # ── Primary Education BA ──────────────────────────────────────────────────
    ("BA-PRIMED","EDU1001",1,1), ("BA-PRIMED","EDU1002",1,1), ("BA-PRIMED","EDU1003",1,1),
    ("BA-PRIMED","EDU1004",1,1),
    ("BA-PRIMED","EDU2001",2,1), ("BA-PRIMED","EDU2002",2,1), ("BA-PRIMED","EDU2003",2,1),
    ("BA-PRIMED","EDU3001",3,1), ("BA-PRIMED","EDU3002",3,1),
    # Education Studies BA
    ("BA-EDST","EDU1001",1,1), ("BA-EDST","EDU1002",1,1), ("BA-EDST","EDU1003",1,1),
    ("BA-EDST","EDU1004",1,0),
    ("BA-EDST","EDU2001",2,1), ("BA-EDST","EDU2003",2,1),
    ("BA-EDST","EDU3002",3,1),
    # Early Childhood Studies BA
    ("BA-ECS","EDU1001",1,1), ("BA-ECS","EDU1002",1,1), ("BA-ECS","EDU1004",1,1),
    ("BA-ECS","EDU2001",2,1), ("BA-ECS","EDU2003",2,1),
    ("BA-ECS","EDU3002",3,1),
    # Special Educational Needs BA
    ("BA-SEN","EDU1001",1,1), ("BA-SEN","EDU1002",1,1), ("BA-SEN","EDU1004",1,1),
    ("BA-SEN","EDU2001",2,1), ("BA-SEN","EDU2002",2,1), ("BA-SEN","EDU2003",2,1),
    ("BA-SEN","EDU3002",3,1),
    # PGCE Primary (postgrad)
    ("PGCE-PRI","EDU2002",1,1), ("PGCE-PRI","EDU3001",1,1),
    # PGCE Secondary (postgrad)
    ("PGCE-SEC","EDU2002",1,1), ("PGCE-SEC","EDU3001",1,1),
    # Education Studies MSc (postgrad)
    ("MSC-EDST","EDU2003",1,1), ("MSC-EDST","EDU3002",1,1),
    # Education MA (postgrad)
    ("MA-EDU","EDU2001",1,1), ("MA-EDU","EDU2003",1,1), ("MA-EDU","EDU3002",1,1),
    # ── Social Work BA ────────────────────────────────────────────────────────
    ("BA-SW","SWK1001",1,1), ("BA-SW","SWK1002",1,1), ("BA-SW","SWK1003",1,1),
    ("BA-SW","SWK1004",1,1),
    ("BA-SW","SWK2001",2,1), ("BA-SW","SWK2002",2,1), ("BA-SW","SWK2003",2,1),
    ("BA-SW","SWK3001",3,1), ("BA-SW","SWK3002",3,1),
    # Sociology BA
    ("BA-SOC","SWK1001",1,1), ("BA-SOC","SWK1002",1,1), ("BA-SOC","CRM1003",1,1),
    ("BA-SOC","SWK2002",2,1), ("BA-SOC","SWK2003",2,1), ("BA-SOC","CRM2001",2,0),
    ("BA-SOC","SWK3002",3,1),
    # Sociology and Social Work BA
    ("BA-SOCSW","SWK1001",1,1), ("BA-SOCSW","SWK1002",1,1), ("BA-SOCSW","SWK1003",1,1),
    ("BA-SOCSW","SWK1004",1,1),
    ("BA-SOCSW","SWK2001",2,1), ("BA-SOCSW","SWK2002",2,1), ("BA-SOCSW","SWK2003",2,1),
    ("BA-SOCSW","SWK3001",3,1), ("BA-SOCSW","SWK3002",3,1),
    # Social Work MSc (postgrad)
    ("MSC-SW","SWK2002",1,1), ("MSC-SW","SWK2003",1,1), ("MSC-SW","SWK3001",1,1),
    ("MSC-SW","SWK3002",1,1),
    # ── Journalism BA ─────────────────────────────────────────────────────────
    ("BA-JOUR","MED1001",1,1), ("BA-JOUR","MED1002",1,1),
    ("BA-JOUR","MED2001",2,1), ("BA-JOUR","MED2002",2,1),
    ("BA-JOUR","BUS3002",3,1),
    # Media and Communication BA
    ("BA-MCOM","MED1001",1,1), ("BA-MCOM","MED1002",1,1),
    ("BA-MCOM","MED2001",2,1),
    ("BA-MCOM","BUS3002",3,1),
    # English BA
    ("BA-ENG","ENG1001",1,1), ("BA-ENG","ENG1002",1,1),
    ("BA-ENG","ENG2001",2,1),
    ("BA-ENG","ENG2002",3,1),
    # English and Creative Writing BA
    ("BA-ENGCW","ENG1001",1,1), ("BA-ENGCW","ENG1002",1,1),
    ("BA-ENGCW","ENG2001",2,1),
    ("BA-ENGCW","ENG2002",3,1),
    # History BA (links to social science modules as no dedicated history modules)
    ("BA-HIST","EDU1001",1,0), ("BA-HIST","CRM1001",1,0), ("BA-HIST","SWK2003",2,0),
    ("BA-HIST","ENG2002",3,1),
    # History and Politics BA
    ("BA-HISTPOL","EDU1001",1,0), ("BA-HISTPOL","CRM1001",1,0), ("BA-HISTPOL","CRM2001",2,0),
    ("BA-HISTPOL","ENG2002",3,1),
    # Theology and Religious Studies BA
    ("BA-THEO","EDU1001",1,0), ("BA-THEO","EDU1002",1,0), ("BA-THEO","ENG2002",3,1),
    # English MA (postgrad)
    ("MA-ENG","ENG2001",1,1), ("MA-ENG","ENG2002",1,1),
    # Geography with Data Science BSc
    ("BSC-GEODES","GEO1006",1,1), ("BSC-GEODES","GEO1013",1,1), ("BSC-GEODES","GEO1107",1,1),
    ("BSC-GEODES","CSY1065",1,1), ("BSC-GEODES","CSY2040",2,0),
    # Environmental Management MSc (postgrad)
    ("MSC-ENV","ENV1127",1,1), ("MSC-ENV","ENV1128",1,1), ("MSC-ENV","ENV1129",1,1),
    ("MSC-ENV","GEO1108",1,0),
    # Public Health MSc
    ("MSC-PUBH","NUR1004",1,1), ("MSC-PUBH","BUS2006",1,0), ("MSC-PUBH","PSY2004",1,0),
    ("MSC-PUBH","SWK2003",1,0),
    # ── Marketing BSc ─────────────────────────────────────────────────────────
    ("BSC-MKT","MKT1001",1,1), ("BSC-MKT","MKT1002",1,1), ("BSC-MKT","MKT1003",1,1),
    ("BSC-MKT","MKT1004",1,1), ("BSC-MKT","MKT1005",1,1),
    ("BSC-MKT","MKT2001",2,1), ("BSC-MKT","MKT2002",2,1), ("BSC-MKT","MKT2003",2,1),
    ("BSC-MKT","MKT2004",2,1),
    ("BSC-MKT","MKT3001",3,1), ("BSC-MKT","MKT3002",3,1), ("BSC-MKT","MKT3003",3,0),
    # Fashion Marketing and Promotion BA
    ("BA-FMKT","MKT1001",1,1), ("BA-FMKT","MKT1002",1,1), ("BA-FMKT","FSH1122",1,1),
    ("BA-FMKT","MKT2001",2,1), ("BA-FMKT","MKT2002",2,1), ("BA-FMKT","MKT2004",2,1),
    ("BA-FMKT","MKT3001",3,0), ("BA-FMKT","MKT3002",3,1),
    # Marketing Management Top-Up BA
    ("BA-MKTM","MKT2004",3,1), ("BA-MKTM","MKT3001",3,1), ("BA-MKTM","MKT3002",3,1),
    ("BA-MKTM","MKT3003",3,1),
    # International Marketing Strategy MSc
    ("MSC-IMS","MKT2004",1,1), ("MSC-IMS","MKT3001",1,1), ("MSC-IMS","MKT3002",1,1),
    ("MSC-IMS","MKT3003",1,1), ("MSC-IMS","BUS2005",1,0),
    # ── Nutrition and Lifestyle Medicine BSc ──────────────────────────────────
    ("BSC-NLM","NLM1001",1,1), ("BSC-NLM","NLM1002",1,1), ("BSC-NLM","NLM1003",1,1),
    ("BSC-NLM","NLM1004",1,1), ("BSC-NLM","SLS1035",1,0),
    ("BSC-NLM","NLM2001",2,1), ("BSC-NLM","NLM2002",2,1), ("BSC-NLM","NLM2003",2,1),
    ("BSC-NLM","NLM3001",3,1), ("BSC-NLM","NLM3002",3,1),
    # ── Pharmacology BSc ──────────────────────────────────────────────────────
    ("BSC-PHARM","SLS1013",1,1), ("BSC-PHARM","SLS1019",1,1), ("BSC-PHARM","SLS1051",1,1),
    ("BSC-PHARM","PHAR1001",1,1), ("BSC-PHARM","PHAR1002",1,1), ("BSC-PHARM","PHAR1003",1,1),
    ("BSC-PHARM","PHAR2001",2,1), ("BSC-PHARM","PHAR2002",2,1), ("BSC-PHARM","PHAR2003",2,1),
    ("BSC-PHARM","PHAR3001",3,1), ("BSC-PHARM","PHAR3002",3,1),
    # ── Paramedic Science BSc ─────────────────────────────────────────────────
    ("BSC-PARA","PARA1001",1,1), ("BSC-PARA","PARA1002",1,1), ("BSC-PARA","PARA1003",1,1),
    ("BSC-PARA","PARA1004",1,1),
    ("BSC-PARA","PARA2001",2,1), ("BSC-PARA","PARA2002",2,1), ("BSC-PARA","PARA2003",2,1),
    ("BSC-PARA","PARA3001",3,1), ("BSC-PARA","PARA3002",3,1),
    # ── Operating Department Practice BSc ─────────────────────────────────────
    ("BSC-ODP","ODP1001",1,1), ("BSC-ODP","ODP1002",1,1), ("BSC-ODP","ODP1003",1,1),
    ("BSC-ODP","ODP1004",1,1),
    ("BSC-ODP","ODP2001",2,1), ("BSC-ODP","ODP2002",2,1), ("BSC-ODP","ODP2003",2,1),
    ("BSC-ODP","ODP3001",3,1), ("BSC-ODP","ODP3002",3,1),
    # ── Graphic Design BA ─────────────────────────────────────────────────────
    ("BA-GD","GD1001",1,1), ("BA-GD","GD1002",1,1), ("BA-GD","GD1003",1,1),
    ("BA-GD","GD1004",1,1),
    ("BA-GD","GD2001",2,1), ("BA-GD","GD2002",2,0), ("BA-GD","GD2003",2,0),
    ("BA-GD","GD3001",3,1), ("BA-GD","GD3002",3,1),
    # Graphic Communication Design Top-Up BA
    ("BA-GCD-TU","GD2001",3,1), ("BA-GCD-TU","GD3001",3,1), ("BA-GCD-TU","GD3002",3,1),
    # ── Illustration BA ───────────────────────────────────────────────────────
    ("BA-ILL","ILL1001",1,1), ("BA-ILL","ILL1002",1,1), ("BA-ILL","ILL1003",1,1),
    ("BA-ILL","ILL1004",1,1),
    ("BA-ILL","ILL2001",2,1), ("BA-ILL","ILL2002",2,1),
    ("BA-ILL","ILL3001",3,1),
    # Illustration Top-Up BA
    ("BA-ILL-TU","ILL2001",3,1), ("BA-ILL-TU","ILL3001",3,1),
    # ── Product Design BA ─────────────────────────────────────────────────────
    ("BA-PD","PD1001",1,1), ("BA-PD","PD1002",1,1), ("BA-PD","PD1003",1,1),
    ("BA-PD","PD1004",1,1),
    ("BA-PD","PD2001",2,1), ("BA-PD","PD2002",2,1),
    ("BA-PD","PD3001",3,1),
    # Product Design Top-Up BA
    ("BA-PD-TU","PD2002",3,1), ("BA-PD-TU","PD3001",3,1),
    # ── Interior Architecture BA ──────────────────────────────────────────────
    ("BA-IASD","IASD1001",1,1), ("BA-IASD","IASD1002",1,1), ("BA-IASD","IASD1003",1,1),
    ("BA-IASD","IASD1004",1,1),
    ("BA-IASD","IASD2001",2,1), ("BA-IASD","IASD2002",2,1),
    ("BA-IASD","IASD3001",3,1), ("BA-IASD","IASD3002",3,1),
    # Interior Architecture Top-Up BA
    ("BA-IASD-TU","IASD2001",3,1), ("BA-IASD-TU","IASD3001",3,1), ("BA-IASD-TU","IASD3002",3,1),
    # ── Fine Art BA — Year 2 & 3 ──────────────────────────────────────────────
    ("BA-FA","ART2001",2,1),
    ("BA-FA","ART3001",3,1), ("BA-FA","ART3002",3,1),
]

# ── MODULE LEADERS — maps module_code → (leader_name, leader_email) ──────────
# Used by seed() to populate modules.leader_name / leader_email
MODULE_LEADERS = {
    # Life Sciences / Biomedical Science — from assessment briefs and MyTimetable
    "SLS1035": ("Dr Claire Whitfield",  "c.whitfield@northampton.ac.uk"),
    "SLS1019": ("Jodie Score",          "j.score@northampton.ac.uk"),
    "SLS1021": ("Danielle Jex",         "d.jex@northampton.ac.uk"),
    "SLS1020": ("Mosavar Farahani",     "m.farahani@northampton.ac.uk"),
    "SLS1013": ("Jazmine Cox",          "j.cox@northampton.ac.uk"),
    "SLS1039": ("Gus Lusack",           "g.lusack@northampton.ac.uk"),
    "SLS1051": ("Amit Nathubhai",       "a.nathubhai@northampton.ac.uk"),
    # Computing / AI & Data Science — from real assessment briefs and lecture notes
    "CSY1061": ("Dr Moses Sokunbi",     "m.sokunbi@northampton.ac.uk"),
    "CSY1063": ("Chris Rafferty",       "c.rafferty@northampton.ac.uk"),
    "CSY1064": ("Mark Johnson",         "mark.johnson@northampton.ac.uk"),
    "CSY2088": ("Mu Mu",                "m.mu@northampton.ac.uk"),
    "CSY1020": ("Dr Paul Mensah",       "p.mensah@northampton.ac.uk"),
    "CSY2021": ("Dr Amir Hassan",       "a.hassan@northampton.ac.uk"),
    # Year 2 BSc AI & Data Science — from real MyTimetable export
    "CSY2082": ("Mu Mu",                "m.mu@northampton.ac.uk"),
    "CSY2081": ("Oluseyi Oyedeji",      "o.oyedeji@northampton.ac.uk"),
    "CSY2087": ("Yinghui Zhang",        "y.zhang@northampton.ac.uk"),
    "CSY2089": ("Thomas Butler",        "t.butler@northampton.ac.uk"),
    "CSY2080": ("Mandy Morrell",        "m.morrell@northampton.ac.uk"),
    # Sport & Exercise Science
    "SPO1003": ("Dr Marcus Reid",       "m.reid@northampton.ac.uk"),
    # Engineering
    "ENG1004": ("Dr James Okonkwo",     "j.okonkwo@northampton.ac.uk"),
    # Art & Design — RH = Richard Hollinshead (confirmed from module timetable)
    "ART1051": ("Richard Hollinshead",  "r.hollinshead@northampton.ac.uk"),
}

# ── STAFF — from real UON course pages ──────────────────────────────────────
# (name, title, email, courses_csv)
STAFF = [
    ("Alexander Lehner","Senior Lecturer in Human Nutrition","","BSC-BIOC,BSC-BIOL,BSC-PHARM"),
    ("Amanda Smallwood","Associate Lecturer (Sport and Exercise)","","BSC-NLM"),
    ("Anastasios Bakaoukas","Senior Lecturer in Games Programming","","BSC-GPROG"),
    ("Andrew Debus","Senior Lecturer in Games Design","","BA-ANIM,BA-GDS"),
    ("Aneesa Dawoojee","Associate Lecturer (Photography)","","BA-PHO"),
    ("Angelique Wisse","Senior Lecturer in Interior Design","","BA-IASD,BA-IASD-TU"),
    ("Anna Jaichner","Associate Lecturer (Music)","","BA-MPROD,BA-PMUS"),
    ("Anthony Iles","Associate Lecturer (Fine Art)","","BA-FA,BA-FA-TU,BA-FAPD-TU"),
    ("Anthony Stepniak","Senior Lecturer in Media and Cultural Theory","","BA-HMP"),
    ("Amir Minai","Senior Lecturer in Computing","","BSC-WCS"),
    ("Alex Tinkler","Lecturer in Product Design","","BA-IASD"),
    ("Bernard Elaho","Lecturer in Project Management","","BSC-PHS"),
    ("Bev Shergold","Senior Lecturer in Nutrition and Lifestyle Medicine","","BSC-NLM"),
    ("Bhav Vaghela","Senior Lecturer in Advanced Nursing","","BSC-PHS"),
    ("Brendon Skinner","Senior Lecturer in Sport Rehabilitation and Injury","","BSC-SREH"),
    ("Brett Baxter","Senior Lecturer Sport Exercise Science (Biomechanics)","","BSC-SES,MSC-SPORT"),
    ("Caroline Lloyd","Senior Lecturer in Fashion","","BA-FSH,BA-FSH-TU"),
    ("Catherine Waite","Senior Lecturer in Geography","","BSC-GEO"),
    ("Chris Gibbs","Senior Lecturer in Graphics and Illustration","","BA-ILL,BA-ILL-TU,BA-GD"),
    ("Chris Holt","Senior Lecturer in Geography","","BSC-GEO,BSC-ENV"),
    ("Daniel Hays","Associate Lecturer (Fine Art)","","BA-FAPD-TU"),
    ("Daniel McCaul","Senior Lecturer in Games Art","","BA-ANIM,BA-GDS"),
    ("Amit Nathubhai","Lecturer in Biomedical Science","","BSC-BMED"),
    ("Alexandra Woodacre","Senior Lecturer in Biomedical Science","","BSC-BMED"),
    ("Danielle Jex","Senior Lecturer in Immunology","","BSC-BMED"),
    ("David Nicholls","Senior Lecturer in Games Programming","","BA-GDS"),
    ("David Young","Senior Lecturer in Molecular Bioscience","","MSC-MOLM"),
    ("Dominic Langdon","Senior Lecturer in Sport Rehabilitation and Injury","","BSC-SREH"),
    ("Douglas Mills","Senior Lecturer in Engineering","","BSC-ENG,MSC-ADM"),
    ("Ela Crouch","Senior Lecturer in Fashion and Fashion Marketing","","BA-FSH,BA-FSH-TU"),
    ("Ellis Celia","Lecturer in Esports Management and Media","","BSC-ESP"),
    ("Emma Buxton","Senior Lecturer in Sport Coaching","","BSC-SPCO,MSC-SPORT"),
    ("Emmeline Child","Senior Lecturer in Fashion","","BA-FSH,BA-FSH-TU"),
    ("Emmett Tams","Senior Lecturer in Acting and Drama","","BA-ACT"),
    ("Faith Tucker","Senior Lecturer in Geography","","BSC-GEO"),
    ("Fiona Barrett","Senior Lecturer in Physiotherapy","","BSC-PHYSIO"),
    ("Fiona Pendleton","Senior Lecturer in Public Health","","MSC-PUBH"),
    ("Friedemann Schaber","Senior Lecturer in Product Design","","BA-PD,BA-PD-TU"),
    ("Gary Davy","Lecturer in Sport Coaching Science","","BSC-ESP"),
    ("Greg Spellman","Senior Lecturer in Geography","","BSC-GEO"),
    ("Gus Lusack","Senior Lecturer in Biomedical Science","","BSC-BMED"),
    ("Jamal Nasir","Lecturer in Biomedical Science","","BSC-BMED"),
    ("Jazmine Cox","Lecturer in Biomedical Science","","BSC-BMED"),
    ("Hayley Walker","Lecturer in Physiotherapy","","BSC-PHYSIO,MSC-PHYSIO"),
    ("James Mason","Senior Lecturer in Physical Education","","BA-PESE"),
    ("James Smith","Senior Lecturer in Graphics and Illustration","","BA-GD,BA-GCD-TU"),
    ("James Xue","Senior Lecturer in Computing","","BSC-CS,BSC-CS-TU,BSC-AIDS"),
    ("Jane Mills","Senior Lecturer in Fashion","","BA-FSH,BA-FSH-TU"),
    ("Jason Dee","Senior Lecturer in Expanded Visual Practice","","BA-PHO"),
    ("Joe Casey","Lecturer in Games Design","","BA-GDS"),
    ("Jodie Score","Senior Lecturer in Microbiology","","BSC-BIOC,BSC-BIOL,BSC-BMED"),
    ("John Hunt","Senior Lecturer in Photography","","BA-PHO,BA-PHO-TU"),
    ("Karen Anthony","Senior Lecturer in Anatomy and Physiology","","BSC-BMED,BSC-BIOC,BSC-BIOL"),
    ("Karen Woolley","Senior Lecturer in Education (ITE PE)","","BA-PESE"),
    ("Laura Dawson","Lecturer in Sport Coaching and Performance Analysis","","BSC-SPCO"),
    ("Lee Machado","Senior Lecturer in Biomedical Science","","BSC-BMED"),
    ("Mosavar Farahani","Senior Lecturer in Genetics and Molecular Biology","","BSC-BMED,BSC-BIOC,BSC-BIOL"),
    ("Laura Riddell","Lecturer in Physiotherapy","","BSC-PHYSIO,MSC-PHYSIO"),
    ("Laura Stonys","Senior Lecturer in Hair, Make Up and Prosthetics","","BA-HMP"),
    ("Lee Waters","Senior Lecturer in Sport Psychology","","BSC-PSYSE"),
    ("Leo Watkins","Senior Lecturer in Sport Media and Marketing","","BSC-ESP"),
    ("Lewis Sanderson","Senior Lecturer in Computer Games Development","","BA-ANIM"),
    ("Lisa Lapidge","Senior Lecturer in Acting","","BA-ACT"),
    ("Louise Bird","Senior Lecturer in Graphics and Illustration","","BA-ILL,BA-ILL-TU"),
    ("Louise Clarke","Associate Lecturer (Fine Art)","","BA-FA"),
    ("Lucy Zhu","Senior Lecturer in Esports","","BSC-ESP,MSC-SPORT"),
    ("Luke Clarke","Lecturer in Acting","","BA-ACT"),
    ("Mairi Mulvenna","Senior Lecturer in Sport Psychology","","BSC-PSYSE"),
    ("Mandy Morrell","Senior Lecturer in Computing","","BSC-CS,BSC-SE"),
    ("Mark Johnson","Senior Lecturer in Computing","","BSC-CS,BSC-SE,MSC-CSE,BSC-AIDS,BSC-ENG"),
    ("Mark Thursby","Senior Lecturer in Music","","BA-MPROD,BA-MPROD-TU,BA-PMUS-TU"),
    ("Matt Carpenter","Lecturer in Sport, Exercise and Health","","BSC-SES"),
    ("Michael Bell","Lecturer in Music","","BA-MPROD"),
    ("Michael Evans","Senior Lecturer in Painting","","BA-FA-TU"),
    ("Michael Porter","Senior Lecturer in Sport and Exercise Physiology","","BSC-SES,MSC-SPORT"),
    ("Michelle Daly","Lecturer in Sport Rehabilitation and Conditioning","","BSC-SREH"),
    ("Michelle Keegan","Senior Lecturer in Printmaking","","BA-FA,BA-FA-TU,BA-FAPD-TU"),
    ("Mike Kennedy","Senior Lecturer in Environmental Science","","BSC-ENV"),
    ("Mohammad Ghaleeh","Senior Lecturer in Mechanical Engineering and Design","","BSC-ENG,MSC-ADM"),
    ("Nathan Thompson","Lecturer in Sport Rehabilitation and Conditioning","","BSC-SREH"),
    ("Natasha Slater","Lecturer in Physiotherapy","","BSC-PHYSIO,MSC-PHYSIO"),
    ("Nawar Al-Esawi","Senior Lecturer in Mechanical Engineering","","BENG-MECH"),
    ("Nnaemeka Madumere","Senior Lecturer in Project Management","","BSC-PHS"),
    ("Owain Rose","Senior Lecturer in Acting","","BA-ACT"),
    ("Paul Hill","Senior Lecturer in Graphic Communication Design","","BA-GD,BA-GCD-TU"),
    ("Paul Hines","Senior Lecturer in Product Design","","BA-PD,BA-PD-TU"),
    ("Paul Morrison","Senior Lecturer in Acting","","BA-ACT"),
    ("Richard Hollinshead","Senior Lecturer in Sculpture and Spatial Practice","","BA-IASD"),
    ("Richard Whitehead","Senior Lecturer in Photography","","BA-PHO,BA-PHO-TU"),
    ("Rob Smith","Lecturer in Sport Rehabilitation and Conditioning","","BSC-SREH"),
    ("Robert Lyon","Senior Lecturer in Exercise and Health Psychology","","BSC-PSYSE"),
    ("Ruth Copeland-Phillips","Senior Lecturer in Waste Management","","BSC-GEO,BSC-ENV"),
    ("Rory ONeill","Senior Lecturer in Acting","","BA-ACT"),
    ("Saeed Nayeri","Senior Lecturer in Project Management","","BSC-PHS"),
    ("Sally Knight","Lecturer in Physiotherapy","","BSC-PHYSIO,MSC-PHYSIO"),
    ("Saul Cuttell","Senior Lecturer in Sports and Exercise Science","","BSC-SES"),
    ("Scott Gunning","Lecturer in Sport and Exercise Psychology","","BSC-PSYSE"),
    ("Shafqat Rasool","Senior Lecturer in Mechanical Engineering and Design","","BSC-ENG,MSC-ADM"),
    ("Stace Constantinou","Senior Lecturer in Music","","BA-MPROD,BA-MPROD-TU,BA-PMUS-TU,BA-HMP"),
    ("Stefan Gant","Senior Lecturer in Drawing and Digital Practice","","BA-FA-TU,BA-FAPD-TU"),
    ("Thomas Butler","Senior Lecturer in Computing","","BSC-CS"),
    ("Tim Smart","Senior Lecturer in Music","","BA-MPROD,BA-PMUS"),
    ("Toby Tonkin","Senior Lecturer in Physical Geography and Environmental Science","","BSC-GEO,BSC-ENV"),
    ("Tony Platt","Associate Lecturer (Music)","","BA-MPROD-TU"),
    ("Tracey Ali","Senior Lecturer in Leadership in Health and Social Care","","BSC-PHS"),
    ("Triantafyllos Kanakis","Senior Lecturer in Computing","","MSC-CSE,MSC-COMP"),
    ("Vicki Dean","Senior Lecturer for the Integrated Foundation Year Studies","","BA-FSH,BA-FSH-TU"),
    ("Victory Olorunnipa","Lecturer in Public Health","","MSC-PUBH"),
    ("Vikaas Mistry","Senior Lecturer in Games Design","","BA-ANIM,BA-GDS"),
    ("Yinghui Zhang","Senior Lecturer in Computing","","MSC-CSE"),
    ("Yoshe Watson","Lecturer in Music","","BA-MPROD"),
    ("Yuba Raj Baral","Lecturer in Public Health","","MSC-PUBH"),
    ("Zoe Taylor","Senior Lecturer in Illustration","","BA-ILL,BA-ILL-TU"),
    ("Aidan Ward","Senior Lecturer in Paramedic Science","","BSC-PHS"),
    ("Alex Mouzakitis","Lecturer in Physiotherapy","","BSC-PHYSIO,MSC-PHYSIO"),
    ("Nasir Ahmed","Senior Lecturer in 3D Design","","BA-IASD,BA-IASD-TU"),
    ("Nicola Wombwell","Associate Lecturer (Architecture)","","BA-IASD"),
    ("Rida Wahba","Senior Lecturer in Physiotherapy","","BSC-PHYSIO,MSC-PHYSIO"),
    ("Rachel Morris-Love","Senior Lecturer in Physiotherapy","","BSC-PHYSIO"),
    ("Pierre Bonnaud","Lecturer in Physiotherapy","","MSC-PHYSIO"),
    ("Fiona Barrett","Senior Lecturer in Physiotherapy","","BSC-PHYSIO"),
    ("Merryn Ekberg","Senior Lecturer in Health Sociology","","MSC-MOLM"),
    # Real SLS/BSC staff from MyTimetable & assessment briefs
    ("Dalyan Eldaly","Lecturer in Anatomy and Physiology","d.eldaly@northampton.ac.uk","BSC-BMED,BSC-BIOC,BSC-BIOL"),
    ("Morgan Grainger","Lecturer in Biochemistry and Cell Biology","m.grainger@northampton.ac.uk","BSC-BMED,BSC-BIOC,BSC-BIOL"),
    ("Claire Whitfield","Senior Lecturer in Biomedical Science","c.whitfield@northampton.ac.uk","BSC-BMED,BSC-BIOC,BSC-BIOL"),
    ("Sarah Okafor","Senior Lecturer in Computing","s.okafor@northampton.ac.uk","BSC-AIDS,BSC-CS,MSC-COMP"),
    ("Paul Mensah","Senior Lecturer in Computing","p.mensah@northampton.ac.uk","BSC-AIDS,BSC-CS"),
    ("Amir Hassan","Senior Lecturer in Computing","a.hassan@northampton.ac.uk","BSC-AIDS,BSC-CS,MSC-CSE"),
    ("Marcus Reid","Senior Lecturer in Sport and Exercise Science","m.reid@northampton.ac.uk","BSC-SES,BSC-SPCO"),
    ("James Okonkwo","Senior Lecturer in Engineering","j.okonkwo@northampton.ac.uk","BSC-ENG,BENG-MECH"),
    # From uploaded lecture notes / assessment briefs
    ("Moses Sokunbi","Lecturer in Mathematics for Computing","m.sokunbi@northampton.ac.uk","BSC-AIDS,BSC-CS,BSC-SE,BSC-WCS,BSC-BC"),
    ("Chris Rafferty","Senior Lecturer in Web Development","c.rafferty@northampton.ac.uk","BSC-AIDS,BSC-CS,BSC-SE,BSC-WCS,BSC-BC"),
    # Year 2 BSc AI & DS timetable — real MyTimetable export
    ("Oluseyi Oyedeji","Senior Lecturer in Cloud Computing","o.oyedeji@northampton.ac.uk","BSC-AIDS,BSC-CS,BSC-SE,MSC-COMP"),
    ("Mu Mu","Senior Lecturer in Artificial Intelligence","m.mu@northampton.ac.uk","BSC-AIDS,BSC-CS,BSC-SE,MSC-COMP,MSC-CSE"),
]

# ── DEADLINES — real assessment deadlines from uploaded briefs ────────────────
# (module_code, title, assessment_type, due_date, weight_pct)
# These are seeded as global deadlines visible to all students on that module.
DEADLINES = [
    # CSY2088 — from uploaded assessment brief
    ("CSY2088", "AS1: Project Proposal and Agile Scrum Plan",  "CW", "2025-11-14", 20),
    # CSY1020 — from uploaded assessment brief
    ("CSY1020", "AS2: Python Programming Portfolio",           "CW", "2026-05-22", 60),
    # SLS1035 — from uploaded assessment brief
    ("SLS1035", "AS2: Clinical Case Study",                    "CW", "2025-12-12", 65),
    # CSY2021 — from uploaded assessment brief
    ("CSY2021", "AS1: Comparative Analysis of Sorting and Searching Algorithms", "CW", "2026-03-06", 40),
    # SPO1003 — from uploaded assessment brief
    ("SPO1003", "AS1: Laboratory Practical Report",            "CW", "2025-11-28", 40),
    # ENG1004 — from uploaded assessment brief
    ("ENG1004", "AS2: Team Design Project",                    "CW", "2025-12-19", 70),
    # ART1051 — confirmed from Bodies module timetable (BA Fine Art 2024-25)
    # Wk16 Fri 10/01/25: curation/install; Wk17 Thu 16/01/25: Digital Portfolio via NILE;
    # Wk18 Wed 22/01/25: Theory Blogs via NILE; Wk17 Mon-Tue: Studio (in-person)
    ("ART1051", "Summative Assessment: Studio (in-person)",    "PR", "2025-01-13", 40),
    ("ART1051", "Summative Assessment: Digital Portfolio",      "CW", "2025-01-16", 35),
    ("ART1051", "Summative Assessment: Theory Blogs",           "CW", "2025-01-22", 25),
    # CSY1020 AS1 — from uploaded 21.pdf (Problem Solving and Programming)
    ("CSY1020", "AS1: Python Programming Tasks (Loops, Functions, File I/O)", "CW", "2024-11-08", 40),
    # CSY1063 — from uploaded AS1 brief (Web Development)
    ("CSY1063", "AS1: Responsive Portfolio Website & GitHub Repository",      "CW", "2025-03-16", 50),
    # CSY1064 — from uploaded resit brief (Software Engineering Fundamentals)
    ("CSY1064", "AS1 Resit: Systems Analysis Technical Report",               "CW", "2025-04-20", 75),
    # ── BSc AI & Data Science Year 2 — Spring 2026 deadlines ──────────────────
    # CSY2081 — from uploaded AS2 brief (Cloud Computing and Big Data)
    ("CSY2081", "AS2: Designing a Cloud-Native Big Data Architecture",         "CW", "2026-05-26", 60),
    ("CSY2081", "AS2: Video Demonstration (10 min)",                           "CW", "2026-05-26", 60),
    # CSY2080 — Relational Databases typical Spring deadline
    ("CSY2080", "AS2: Database Design and SQL Implementation",                 "CW", "2026-05-29", 60),
    # CSY2087 — Data Structures and Algorithms Autumn exam/coursework
    ("CSY2087", "AS1: Algorithm Implementation Portfolio",                     "CW", "2025-12-05", 50),
    ("CSY2087", "AS2: Complexity Analysis and Problem Solving Report",         "CW", "2026-01-16", 50),
    # CSY2082 — Introduction to AI Autumn coursework
    ("CSY2082", "AS1: AI Search and Knowledge Representation Report",          "CW", "2025-12-12", 50),
    # CSY2089 — Web Programming Autumn coursework
    ("CSY2089", "AS1: Full-Stack Web Application",                             "CW", "2025-12-19", 60),
    ("CSY2089", "AS2: RESTful API and Deployment",                             "CW", "2026-04-24", 40),
    # CSY2088 — Group Project full-year
    ("CSY2088", "AS2: Working AI Application Demo and Final Report",           "CW", "2026-05-08", 80),
]

FAQS = [
    # (category, question, answer, keywords)
    ("Library", "What are the library opening hours?",
     "The Learning Hub at Waterside Campus is open Monday to Friday 8am to 10pm, Saturday 10am to 6pm, and Sunday 12pm to 6pm. Hours may vary during exam periods and university holidays. Check lib.northampton.ac.uk for live updates.",
     "library,hours,learning hub,open,times"),

    ("Library", "How do I access e-books and online journals?",
     "Log in to the library portal at lib.northampton.ac.uk with your UON username and password. You can access thousands of e-books and journals via ProQuest, EBSCOhost, ScienceDirect, and Sage. The library also provides access to LinkedIn Learning and Kanopy.",
     "library,ebooks,journals,online,access,database"),

    ("Library", "How many books can I borrow and for how long?",
     "Undergraduates can borrow up to 15 items for 3 weeks (renewable online). Postgraduates can borrow up to 20 items. Short loan items are for 3 days only. You can renew up to 5 times online via the library portal.",
     "borrow,books,loan,renew,library"),

    ("IT", "How do I connect to the UON Wi-Fi on campus?",
     "Connect to the UoN-Connect network with your student username and password. Eduroam is also available and works across universities worldwide. Set it up via eduroam.northampton.ac.uk.",
     "wifi,internet,connect,eduroam,network,campus"),

    ("IT", "How do I access NILE (the virtual learning environment)?",
     "NILE (Northampton Integrated Learning Environment) is at nile.northampton.ac.uk. Log in with your student username and university password. NILE hosts your module materials, assignment submissions, and grades.",
     "NILE,VLE,login,assignment,submission,online learning"),

    ("IT", "How do I submit an assignment on NILE?",
     "Log into NILE, go to your module, click Assessments and Grades, then find the relevant assignment link. Upload your file and click Submit. You will receive an email confirmation and a Turnitin originality report. Always check the submission deadline — it is shown in BST or GMT.",
     "NILE,assignment,submit,submission,Turnitin,deadline,upload"),

    ("Wellbeing", "Where can I get mental health support on campus?",
     "The Student Wellbeing Team is based in the Student Hub at Waterside Campus. Book a counselling appointment online via studenthub.northampton.ac.uk or call 01604 892696. Same-day crisis appointments are available. The Samaritans helpline (116 123) is free and available 24/7.",
     "mental health,counselling,wellbeing,support,crisis,anxiety,stress,depression"),

    ("Wellbeing", "What is the Student Hub and where is it?",
     "The Student Hub is your one-stop support centre, located on the ground floor of The Senate at Waterside Campus. It covers academic support, financial advice, wellbeing, disability services, international student support, and careers. Open Monday to Friday 9am to 5pm.",
     "student hub,support,senate,disability,advice,financial,career"),

    ("Finance", "How do I apply for Student Finance?",
     "Apply at studentfinance.gov.uk (England students). Apply as early as possible as the deadline is usually around May to June before your start date. UON's Finance team can help — contact money@northampton.ac.uk.",
     "student finance,loan,grant,tuition fee,maintenance loan,money,SFE"),

    ("Finance", "What financial hardship support is available?",
     "UON has a Student Welfare Fund for students in unexpected financial difficulty. Apply via the Student Hub. Specific bursaries are available for care leavers, estranged students, and those from low-income households. Contact wellbeing@northampton.ac.uk for guidance.",
     "hardship,financial,bursary,emergency,fund,money,welfare"),

    ("Accommodation", "Where is university accommodation located?",
     "UON's Waterside Halls are adjacent to the campus on Waterside Way, Northampton NN1 5PH. Rooms range from en-suite to shared facilities. Apply at accommodation.northampton.ac.uk. Private accommodation is also available in the town centre, a short walk or bus ride away.",
     "accommodation,halls,room,housing,waterside,live,student flat"),

    ("Exams", "What should I do if I miss an exam due to illness?",
     "Submit a Mitigating Circumstances claim via NILE or the Student Hub as soon as possible. Provide evidence such as a doctor's note. If approved, you may be granted a deferred assessment. Deadlines for mitigation submissions are strict — usually within 5 working days of the assessment.",
     "missed exam,mitigating circumstances,illness,mitigation,defer,sick,MC"),

    ("Exams", "Where can I find my exam timetable?",
     "Personal exam timetables are published on NILE and the student portal (my.northampton.ac.uk) approximately 6 weeks before the exam period. Check your UON email regularly for notifications. Exams are held at Waterside Campus unless otherwise stated.",
     "exam timetable,exams,schedule,when,location"),

    ("Academic", "How do I request an extension for an assignment?",
     "You can request a standard 7-day self-certification extension directly on NILE without any evidence for most assignments (up to twice per academic year). For longer extensions, submit a Mitigating Circumstances form with supporting evidence via NILE before the original deadline.",
     "extension,deadline,assignment,mitigation,late,extra time"),

    ("Academic", "What referencing style does UON use?",
     "UON uses Harvard referencing as its default. Your module handbook may specify an alternative (APA, IEEE, etc.) so always follow module-specific guidance. The library's RefZone at lib.northampton.ac.uk/refzone has full Harvard referencing guides and examples.",
     "referencing,Harvard,APA,IEEE,citation,bibliography,RefZone,reference"),

    ("Campus", "Where can I eat on campus?",
     "Waterside Campus has several dining options including The Exchange (main restaurant), Costa Coffee, Subway, and grab-and-go outlets. The SU Bar also serves food during opening hours. Northampton town centre market square is a 5-minute walk away with more options.",
     "food,eat,restaurant,canteen,campus,cafe,coffee,lunch"),

    ("Campus", "Where is the gym and how do I get access?",
     "The Active UON sports centre is on campus at Waterside. Students get discounted membership from around 15 pounds per month. Join online at active.northampton.ac.uk. Facilities include a gym, sports hall, and fitness classes.",
     "gym,sports,fitness,active,exercise,membership,centre"),

    ("Careers", "How can I find part-time work or placements?",
     "UON's Careers and Employment team is in the Student Hub. Visit careers.northampton.ac.uk for job listings, placement support, and CV workshops. The Northampton Employment Promise guarantees a paid work experience opportunity for students who complete certain activities.",
     "jobs,part-time,placement,work experience,career,employment,CV,internship"),

    ("International", "Where do I get visa and immigration advice?",
     "The International Student Advisory Service (ISAS) is based in the Student Hub. Email international@northampton.ac.uk or call 01604 892134. They advise on Student visa compliance, extensions, and working conditions. Always get official advice before working or travelling.",
     "visa,international,immigration,student visa,ISAS,passport,CAS"),

    ("Academic", "How does the grading system work at UON?",
     "UON uses a percentage-based grading system. First Class is 70% and above, Upper Second (2:1) is 60-69%, Lower Second (2:2) is 50-59%, Third Class is 40-49%, and below 40% is a fail. Your final degree classification is calculated from Year 2 and Year 3 module results combined.",
     "grades,marks,classification,first,2:1,2:2,third,fail,degree,percentage"),

    ("Finance", "How much are tuition fees at UON?",
     "For 2026/27: UK/Home full-time undergraduate students pay £9,790 per year. Part-time undergraduate study is charged at £1,630 per 20-credit module. International undergraduate students pay £18,500 per year. Postgraduate taught (MSc/MA) fees are £8,700 for UK students and £19,000 for international students. Fee levels are confirmed in your offer letter. Check northampton.ac.uk/fees for the most current figures.",
     "fees,tuition,cost,pay,international,home,uk,undergraduate,postgraduate,how much,9790"),

    ("Finance", "Are there any scholarships or bursaries at UON?",
     "UON offers several scholarships: the Vice-Chancellor's Scholarship for high-achieving students (up to £3,000 off fees), the Care Leavers Bursary, the Estranged Students Bursary, and various subject-specific awards. International students may be eligible for the International Excellence Scholarship. Check northampton.ac.uk/scholarships or contact money@northampton.ac.uk for current offers and eligibility.",
     "scholarship,bursary,discount,award,funding,free,money,international,care leaver"),
]

CAMPUS_SERVICES = [
    # (name, description, location, hours, contact, website)
    ("Learning Hub (Library)",
     "Main library with over 200,000 resources, silent and group study spaces, printing, and 24/7 digital access.",
     "Waterside Campus — Central Building, Ground Floor",
     "Mon-Fri 8am-10pm, Sat 10am-6pm, Sun 12pm-6pm",
     "01604 892700", "lib.northampton.ac.uk"),

    ("Student Hub",
     "One-stop support centre for academic, financial, disability, wellbeing, and international student services.",
     "The Senate, Waterside Campus, Ground Floor",
     "Mon-Fri 9am-5pm",
     "01604 892696", "studenthub.northampton.ac.uk"),

    ("IT Service Desk",
     "Help with university systems, NILE, email, Wi-Fi, computer access, and software installation.",
     "Learning Hub — IT Helpdesk Counter",
     "Mon-Fri 8:30am-5:30pm",
     "01604 892269", "it.northampton.ac.uk"),

    ("Student Wellbeing and Counselling",
     "Free counselling, mental health support, and crisis appointments for all enrolled students.",
     "Student Hub, Waterside Campus",
     "Mon-Fri 9am-5pm (crisis same-day)",
     "wellbeing@northampton.ac.uk", "studenthub.northampton.ac.uk/wellbeing"),

    ("Careers and Employment",
     "CV advice, job listings, placement support, interview preparation, and the Northampton Employment Promise.",
     "Student Hub, Waterside Campus",
     "Mon-Fri 9am-5pm",
     "careers@northampton.ac.uk", "careers.northampton.ac.uk"),

    ("Students' Union (NUSU)",
     "Social events, student societies, sport clubs, student representation, and the SU Bar.",
     "Waterside Campus — SU Building",
     "Mon-Fri 9am-late (bar hours vary)",
     "su@northampton.ac.uk", "northamptonsu.com"),

    ("Active UON Sports Centre",
     "On-campus gym, sports hall, fitness classes, and sports teams. Student membership available.",
     "Waterside Campus — Sports Block",
     "Mon-Fri 7am-10pm, Sat-Sun 9am-6pm",
     "01604 892888", "active.northampton.ac.uk"),

    ("International Student Advisory Service (ISAS)",
     "Visa guidance, travel letters, immigration compliance, and support for international students.",
     "Student Hub, Waterside Campus",
     "Mon-Fri 9am-5pm",
     "international@northampton.ac.uk", "northampton.ac.uk/international"),

    ("Disability and Dyslexia Service",
     "Support for students with disabilities, learning differences, and mental health conditions — including exam adjustments and DSA guidance.",
     "Student Hub, Waterside Campus",
     "Mon-Fri 9am-5pm",
     "disability@northampton.ac.uk", "studenthub.northampton.ac.uk/disability"),

    ("Finance and Money Advice",
     "Student loan queries, hardship funds, bursaries, budget advice, and emergency financial support.",
     "Student Hub, Waterside Campus",
     "Mon-Fri 9am-5pm",
     "money@northampton.ac.uk", "northampton.ac.uk/fees-and-funding"),

    ("Chaplaincy and Multifaith Centre",
     "Spiritual support, quiet reflection, multifaith prayer room, and chaplaincy services for all faiths and none.",
     "Waterside Campus — Chapel Suite",
     "Open daily during campus hours",
     "chaplaincy@northampton.ac.uk", "northampton.ac.uk/chaplaincy"),

    ("Campus Medical Centre",
     "GP-style health services for students registered with the campus practice. Nurse appointments and health advice.",
     "Waterside Campus — Health Centre",
     "Mon-Fri 8:30am-6pm (appointments)",
     "01604 603080", "northampton.ac.uk/health"),
]


# ──────────────────────────────────────────────────────────
#  SEED FUNCTION
# ──────────────────────────────────────────────────────────
def seed():
    init_db()
    conn = get_conn()
    cur = conn.cursor()

    # ── Wipe all existing data ──────────────────────────────
    tables = [
        "quiz_results", "user_timetable", "user_documents", "chat_history",
        "reminders", "quiz_questions", "timetable", "deadlines",
        "course_modules", "users", "modules", "courses", "faqs", "campus_services",
        "staff"
    ]
    for t in tables:
        try:
            cur.execute(f"DELETE FROM {t}")
        except Exception:
            pass
    conn.commit()

    # ── Courses ─────────────────────────────────────────────
    course_id_map = {}
    for code, name, level, duration, dept in COURSES:
        cur.execute(
            "INSERT OR IGNORE INTO courses (code, name, level, duration, department) VALUES (?,?,?,?,?)",
            (code, name, level, duration, dept)
        )
        row = conn.execute("SELECT id FROM courses WHERE code=?", (code,)).fetchone()
        if row:
            course_id_map[code] = row["id"]

    # ── Modules ─────────────────────────────────────────────
    module_id_map = {}
    for code, name, level, credits, desc, sem in MODULES:
        cur.execute(
            "INSERT OR IGNORE INTO modules (code, name, level, credits, description, semester) VALUES (?,?,?,?,?,?)",
            (code, name, level, credits, desc, sem)
        )
        row = conn.execute("SELECT id FROM modules WHERE code=?", (code,)).fetchone()
        if row:
            module_id_map[code] = row["id"]

    # ── Module Leaders ────────────────────────────────────
    for mcode, (lname, lemail) in MODULE_LEADERS.items():
        cur.execute(
            "UPDATE modules SET leader_name=?, leader_email=? WHERE UPPER(code)=UPPER(?)",
            (lname, lemail, mcode)
        )

    # ── Course-Module Links ──────────────────────────────────
    for ccode, mcode, year, compulsory in COURSE_MODULES:
        cid = course_id_map.get(ccode)
        mid = module_id_map.get(mcode)
        if cid and mid:
            try:
                cur.execute(
                    "INSERT OR IGNORE INTO course_modules (course_id, module_id, year, compulsory) VALUES (?,?,?,?)",
                    (cid, mid, year, compulsory)
                )
            except Exception:
                pass

    # ── FAQs ────────────────────────────────────────────────
    for cat, q, a, kw in FAQS:
        cur.execute(
            "INSERT INTO faqs (category, question, answer, keywords) VALUES (?,?,?,?)",
            (cat, q, a, kw)
        )

    # ── Staff ────────────────────────────────────────────────
    seen_staff = set()
    for name, title, email, courses in STAFF:
        key = name.strip().lower()
        if key in seen_staff:
            continue
        seen_staff.add(key)
        cur.execute(
            "INSERT OR IGNORE INTO staff (name, title, email, courses) VALUES (?,?,?,?)",
            (name, title, email, courses)
        )

    # ── Campus Services ─────────────────────────────────────
    for name, desc, loc, hrs, contact, web in CAMPUS_SERVICES:
        cur.execute(
            "INSERT INTO campus_services (name, description, location, hours, contact, website) VALUES (?,?,?,?,?,?)",
            (name, desc, loc, hrs, contact, web)
        )

    # ── Deadlines ────────────────────────────────────────────
    for mcode, title, atype, due_date, weight in DEADLINES:
        mod = conn.execute("SELECT id FROM modules WHERE UPPER(code)=UPPER(?)", (mcode,)).fetchone()
        if mod:
            cur.execute(
                "INSERT INTO deadlines (module_id, title, type, due_date, weight_pct, submission_via) VALUES (?,?,?,?,?,?)",
                (mod["id"], title, atype, due_date, weight, "NILE")
            )
        else:
            print(f"  ⚠️  Deadline skipped — module {mcode} not found")

    conn.commit()
    conn.close()

    # ── Demo account — assign to BSc Computer Science, Year 2 ─
    _c = get_conn()
    cs_course = _c.execute("SELECT id FROM courses WHERE code='BSC-CS'").fetchone()
    _c.close()
    demo_course_id = cs_course["id"] if cs_course else None
    ok, msg = register_user("DEMO001", "Demo Student", "demo@northampton.ac.uk", "demo1234", demo_course_id, 2)
    print(f"  {'✅' if ok else '⚠️ '} Demo Student: {msg} (BSc CS, Year 2)")

    n_courses   = len(COURSES)
    n_modules   = len(MODULES)
    n_links     = len(COURSE_MODULES)
    n_faqs      = len(FAQS)
    n_depts     = len(set(c[4] for c in COURSES))
    n_cats      = len(set(f[0] for f in FAQS))
    n_services  = len(CAMPUS_SERVICES)
    n_staff     = len(seen_staff)
    n_deadlines = len(DEADLINES)
    n_leaders   = len(MODULE_LEADERS)

    print(f"\n✅ Database seeded:")
    print(f"   📚 {n_courses} courses across {n_depts} departments")
    print(f"   📖 {n_modules} modules ({n_links} course-module links, {n_leaders} module leaders)")
    print(f"   👩‍🏫 {n_staff} staff members")
    print(f"   📅 {n_deadlines} assessment deadlines")
    print(f"   ❓ {n_faqs} FAQs across {n_cats} categories")
    print(f"   🏢 {n_services} campus services")
    print(f"   🔑 Demo login: DEMO001 / demo1234")


if __name__ == "__main__":
    seed()
