// Казахские тексты, которых не хватало в KK, чтобы включить казахский язык в переключателе:
// промокод, доставка, страница сотрудника, ошибки сервера, описания категорий и книг.
// Ключ — английский текст (как в STAFF_PHRASES и CATALOG_PHRASES.ru), значение — перевод.

export const KK_EXTRA_PHRASES: Record<string, string> = {
  // Поиск
  'Search books': 'Кітап іздеу', 'Search': 'Іздеу',
  'Novels, fairy tales, fantasy and self-development books.': 'Романдар, ертегілер, фэнтези және өзін-өзі дамыту кітаптары.',

  // Промокод
  'Promo code': 'Промокод', 'Apply': 'Қолдану', 'Discount': 'Жеңілдік', 'Free': 'Тегін',
  'This promo code does not exist.': 'Мұндай промокод жоқ.',
  'This promo code has expired.': 'Промокодтың мерзімі өтіп кеткен.',
  'This promo code has already been used up.': 'Бұл промокод таусылып қалды.',
  'You have already used this promo code.': 'Сіз бұл промокодты қолданып қойдыңыз.',
  'Delivery is free when the books cost more than 10,000 ₸.': 'Кітаптар 10 000 ₸-ден асса, жеткізу тегін.',

  // Доставка
  'Delivery status': 'Жеткізу күйі',
  'Being prepared': 'Жиналуда', 'Packed': 'Жиналды', 'On the way': 'Жолда', 'Delivered': 'Жеткізілді',
  'Mark as packed': 'Белгілеу: жиналды', 'Mark as on the way': 'Белгілеу: жолда', 'Mark as delivered': 'Белгілеу: жеткізілді',
  'The delivery status has already changed. Please refresh the page.': 'Жеткізу күйі өзгеріп қойған. Бетті жаңартыңыз.',
  'Only a paid order can be delivered.': 'Тек төленген тапсырысты жеткізуге болады.',
  'No orders at this step.': 'Бұл кезеңде тапсырыс жоқ.',

  // Страница сотрудника
  'Staff': 'Қызметкерлер', 'Staff panel': 'Қызметкер панелі', 'Staff panel · Online Book Shop': 'Қызметкер панелі · Online Book Shop',
  'Email or staff login': 'Email немесе қызметкер логині',
  'Sales, deliveries, stock and support in one place.': 'Сатылым, жеткізу, қойма және қолдау бір бетте.',
  'Month': 'Ай', 'Sales': 'Сатылым', 'Revenue': 'Түсім', 'Paid orders': 'Төленген тапсырыстар',
  'Books sold': 'Сатылған кітаптар', 'Average order': 'Орташа чек',
  'Revenue by month, ₸': 'Айлар бойынша түсім, ₸', 'Book sales by category': 'Санаттар бойынша кітап сатылымы',
  'Best sellers': 'Ең көп сатылған кітаптар', 'No sales this month.': 'Бұл айда сатылым болған жоқ.',
  'Deliveries': 'Жеткізу', 'Stock': 'Қойма', 'Running out': 'Таусылып жатыр',
  'Customers are waiting for': 'Сатып алушылар күтуде', 'Nobody is waiting for a book.': 'Ешкім кітап күтіп отырған жоқ.',
  'All books are in stock.': 'Барлық кітап жеткілікті.', 'Open requests:': 'Ашық өтініштер:', 'overdue:': 'мерзімі өткен:',
  'Open the admin panel': 'Әкімші панелін ашу', 'pcs.': 'дана',
  'You do not have permission to perform this action.': 'Бұл бөлімге рұқсатыңыз жоқ.',

  // Описания категорий
  'Practical books about habits, focus and personal growth.': 'Әдеттер, зейін және жеке өсу туралы практикалық кітаптар.',
  'Stories for young readers — and for the grown-ups who read with them.': 'Жас оқырмандарға және олармен бірге оқитын үлкендерге арналған әңгімелер.',
  'Great novels of Kazakh and Central Asian writers.': 'Қазақ және Орталық Азия жазушыларының ұлы романдары.',
  "Dystopias and science fiction that make you look at today's world differently.": 'Бүгінгі әлемге басқа көзбен қарауға үйрететін антиутопиялар мен ғылыми фантастика.',
  'Magic, dragons and other worlds.': 'Сиқыр, айдаһарлар және басқа әлемдер.',
  'World classics that every reader comes back to.': 'Әр оқырман қайта оралатын әлем классикасы.',
  "Detectives, puzzles and stories you can't put down.": 'Детективтер, жұмбақтар және қолдан түсіргің келмейтін оқиғалар.',
  'Big scientific ideas explained for everyone.': 'Үлкен ғылыми идеялар қарапайым тілмен.',
  'How humanity got to where it is today.': 'Адамзат бүгінгі күнге қалай жетті.',
  'Money, startups and how companies are built.': 'Ақша, стартаптар және компаниялар қалай құрылады.',

  // Ошибки сервера
  'Please log in to leave a review.': 'Пікір қалдыру үшін кіріңіз.',
  'Log in with this email to use a saved address.': 'Сақталған мекенжайды пайдалану үшін осы email арқылы кіріңіз.',
  'Log in with this email to view saved addresses.': 'Сақталған мекенжайларды көру үшін осы email арқылы кіріңіз.',
  'Saved address does not belong to this customer.': 'Бұл сақталған мекенжай басқа сатып алушыға тиесілі.',
  'We could not find this order. Please check the link or the e-mail.': 'Бұл тапсырысты таба алмадық. Сілтемені немесе email-ді тексеріңіз.',
  'Please enter the e-mail that was used for the order.': 'Тапсырыс рәсімделген email-ді көрсетіңіз.',
  'Order is required.': 'Тапсырысты көрсетіңіз.',
  'Must be a number.': 'Сан болуы керек.', 'Cannot be negative.': 'Теріс бола алмайды.',
  'Please enter a delivery address.': 'Жеткізу мекенжайын көрсетіңіз.',
  'Quantity must be 1 or more.': 'Саны 1 немесе одан көп болуы керек.',
  'The card number must have 16 digits.': 'Карта нөмірі 16 цифрдан тұруы керек.',
  'This order has already been paid.': 'Бұл тапсырыс төленіп қойған.',
  'The reservation has expired (15 minutes). Please place the order again.': 'Брондау мерзімі өтті (15 минут). Тапсырысты қайта рәсімдеңіз.',
  'The bank declined the payment: insufficient funds. Please try another card.': 'Банк төлемді қабылдамады: қаражат жеткіліксіз. Басқа картаны қолданып көріңіз.',
  'Please choose a refund reason.': 'Қайтару себебін таңдаңыз.',
  'Payment not found.': 'Төлем табылмады.',
  'This payment has already been refunded.': 'Бұл төлем қайтарылып қойған.',
  'Only a successful payment can be refunded.': 'Тек сәтті төлемді қайтаруға болады.',
  'Only a paid order can be refunded.': 'Тек төленген тапсырысты қайтаруға болады.',
  'This password is too short.': 'Құпиясөз тым қысқа.',
  'It must contain at least 8 characters.': 'Онда кемінде 8 таңба болуы керек.',
  'This password is too common.': 'Бұл құпиясөз тым кең тараған.',
  'This password is entirely numeric.': 'Құпиясөз тек цифрлардан тұра алмайды.',
  'The password is too similar to the username.': 'Құпиясөз пайдаланушы атына тым ұқсас.',
  'The password is too similar to the email address.': 'Құпиясөз email мекенжайына тым ұқсас.',
  'The password is too similar to the first name.': 'Құпиясөз атыңызға тым ұқсас.',

  // Описания книг
  'Stephen Covey describes seven habits that move a person from dependence to independence and then to working well with others. Instead of quick tricks, the book focuses on values, priorities and long-term character.':
    'Стивен Кови адамды тәуелділіктен дербестікке, одан кейін басқалармен бірге жұмыс істей білуге жетелейтін жеті дағдыны сипаттайды. Кітап жылдам тәсілдердің орнына құндылықтар, басымдықтар мен мінез туралы айтады.',
  'Cal Newport argues that the ability to concentrate without distraction is becoming rare and valuable. He explains how to plan focused work, cut down on shallow tasks and train attention like a skill.':
    'Кэл Ньюпорт алаңдамай зейін қою қабілеті сирек әрі құнды бола бастағанын айтады. Ол терең жұмысты жоспарлауды, үстірт тапсырмаларды азайтуды және зейінді дағды ретінде жаттықтыруды түсіндіреді.',
  'Alice follows a White Rabbit down a rabbit hole and finds herself in a strange world of talking animals, a Mad Hatter\'s tea party and a Queen who shouts "Off with their heads!". A playful story full of wordplay and nonsense.':
    'Алиса Ақ Қоянның соңынан ініне секіріп, сөйлейтін жануарлар, Қалпақшының ессіз шай ішуі және «Бастарын шабыңдар!» деп айқайлайтын Патшайым бар оғаш әлемге тап болады. Сөз ойыны мен қисынсыздыққа толы көңілді ертегі.',
  'Wilbur the pig is saved from an early end by his friend Charlotte, a clever spider who writes words in her web. A warm story about friendship, loyalty and growing up.':
    'Уилбур атты торайды өрмегіне сөз жазатын ақылды өрмекші досы Шарлотта құтқарады. Достық, адалдық және есею туралы жылы әңгіме.',
  'An epic trilogy about the history of the Kazakh Khanate — from its founding to the struggle for independence. Khans, warriors and ordinary people of the steppe live through centuries of wars, alliances and hope.':
    'Қазақ хандығының құрылуынан тәуелсіздік үшін күреске дейінгі тарихы туралы эпикалық трилогия. Хандар, батырлар және даланың қарапайым адамдары ғасырлар бойғы соғыстарды, одақтар мен үміттерді бастан кешеді.',
  'A railway worker at a remote steppe junction travels across the desert to bury an old friend. His journey mixes memories of his life, the ancient legend of the mankurt and a story about contact with another civilisation.':
    'Алыс дала разъезіндегі темір жолшы ескі досын жерлеу үшін шөл арқылы жол жүреді. Оның сапарында өмір туралы естеліктер, мәңгүрт туралы көне аңыз және басқа өркениетпен байланыс туралы оқиға тоғысады.',
  'In the World State people are made in laboratories, sorted into castes and kept happy with entertainment and a drug called soma. When an outsider arrives from a reservation, the perfect society starts to look less perfect.':
    'Дүниежүзілік Мемлекетте адамдарды зертханада өсіріп, касталарға бөледі және ойын-сауық пен сома деген есірткі арқылы бақытты етіп ұстайды. Резервациядан бөтен адам келгенде, мінсіз қоғам онша мінсіз болмай шығады.',
  'Guy Montag is a fireman whose job is to burn books. After meeting a curious young neighbour he begins to question his work and secretly reads the books he should destroy.':
    'Гай Монтэг - кітаптарды өртеу жұмысы болып табылатын өрт сөндіруші. Әуесқой жас көршісімен кездескен соң ол өз ісіне күмәнданып, жоюы тиіс кітаптарды жасырын оқи бастайды.',
  "Bilbo Baggins, a hobbit who loves a quiet life, is pulled into an adventure with a wizard and thirteen dwarves. On the way to a dragon's treasure he meets trolls, elves and a creature named Gollum.":
    'Тыныш өмірді жақсы көретін хоббит Бильбо Бэггинс сиқыршы мен он үш гноммен бірге шытырман сапарға аттанады. Айдаһардың қазынасына барар жолда ол троллдерді, эльфтерді және Голлум деген жаратылысты кездестіреді.',
  'A gifted boy named Ged goes to a school of wizards and, out of pride, releases a dark shadow into the world. To survive he must stop running and face it.':
    'Дарынды бала Гед сиқыршылар мектебіне түсіп, тәкаппарлықпен әлемге қара көлеңкені шығарып жібереді. Аман қалу үшін ол қашуды тоқтатып, онымен бетпе-бет кездесуі керек.',
  'Elizabeth Bennet is clever, quick and not afraid to speak her mind. Her meetings with the proud Mr Darcy turn into a story about first impressions, family and changing your opinion.':
    'Элизабет Беннет ақылды, тілі өткір және ойын айтудан қорықпайды. Оның тәкаппар мистер Дарсимен кездесулері алғашқы әсер, отбасы және пікірді өзгерте білу туралы оқиғаға айналады.',
  'A poor former student in St Petersburg commits a crime, convinced that some people stand above ordinary rules. The novel follows his fear, guilt and the inner struggle that comes after.':
    'Петербургтегі кедей бұрынғы студент кейбір адамдар қарапайым ережелерден жоғары тұрады деп сеніп, қылмыс жасайды. Роман оның қорқынышын, кінәсін және одан кейінгі ішкі күресін баяндайды.',
  'A mysterious foreign professor and his strange companions arrive in 1930s Moscow and turn the city upside down. Alongside runs the story of a writer, the woman who loves him and his novel about Pontius Pilate.':
    'Жұмбақ шетелдік профессор мен оның оғаш серіктері 1930 жылдардағы Мәскеуге келіп, қаланы астаң-кестең етеді. Қатар жазушы, оны сүйетін әйел және оның Понтий Пилат туралы романы туралы оқиға өрбиді.',
  'A legend about a giant hound haunts the Baskerville family on the moors of Devon. Sherlock Holmes and Dr Watson must find out whether the danger is supernatural or very human.':
    'Алып ит туралы аңыз Девон батпақтарындағы Баскервильдер әулетіне маза бермейді. Шерлок Холмс пен доктор Ватсон қауіптің табиғаттан тыс па, әлде адамнан ба екенін анықтауы керек.',
  'A snowdrift stops the famous train, and in the morning one of the passengers is found dead. Detective Hercule Poirot has a carriage full of suspects — and each of them has an alibi.':
    'Қар үйіндісі әйгілі пойызды тоқтатады, ал таңертең жолаушылардың бірі өлі табылады. Эркюль Пуароның алдында толы вагон күдікті бар және әрқайсысының алибиі бар.',
  'A murder in the Louvre leaves behind a trail of codes hidden in famous works of art. Professor Robert Langdon and cryptologist Sophie Neveu race across Paris and London to solve the puzzle.':
    'Луврдағы кісі өлтіру әйгілі өнер туындыларына жасырылған шифрлардың ізін қалдырады. Профессор Роберт Лэнгдон мен криптограф Софи Невё жұмбақты шешу үшін Париж бен Лондонды аралап шығады.',
  'Stephen Hawking explains the Big Bang, black holes and the nature of time with almost no formulas. A classic introduction to how physicists think about the universe.':
    'Стивен Хокинг Үлкен жарылысты, қара құрдымдарды және уақыттың табиғатын формуласыз дерлік түсіндіреді. Физиктердің Ғалам туралы қалай ойлайтынына арналған классикалық кіріспе.',
  'Carl Sagan takes the reader on a journey from the origin of life on Earth to distant galaxies. The book tells the story of science and of the people who made its discoveries.':
    'Карл Саган оқырманды Жердегі тіршіліктің пайда болуынан алыс галактикаларға дейін саяхатқа шығарады. Кітап ғылымның және оның ашылуларын жасаған адамдардың тарихын баяндайды.',
  'How did one ordinary species of human come to rule the planet? Harari walks through the cognitive, agricultural and scientific revolutions and asks what they mean for our happiness.':
    'Адамның қарапайым бір түрі қалайша планетаның иесі болды? Харари когнитивтік, аграрлық және ғылыми революцияларды қарастырып, олардың біздің бақытымыз үшін не мағына беретінін сұрайды.',
  'Why did some societies develop writing, technology and empires earlier than others? Jared Diamond looks for the answer in geography, farming and the spread of diseases.':
    'Неге кейбір қоғамдар жазуды, технологияны және империяларды басқалардан ертерек жасады? Джаред Даймонд жауапты географиядан, егіншіліктен және аурулардың таралуынан іздейді.',
  'The author compares the money lessons of his two "dads" — his own father and his best friend\'s father. A simple book about assets, liabilities and why financial literacy matters.':
    'Автор екі «әкесінің» - өз әкесі мен ең жақын досының әкесінің ақша туралы сабақтарын салыстырады. Активтер, пассивтер және қаржылық сауаттылықтың неге маңызды екені туралы қарапайым кітап.',
  'Peter Thiel explains why the best startups create something truly new instead of copying what already exists. Notes on monopolies, founders and thinking about the future.':
    'Питер Тиль үздік стартаптар бар нәрсені көшірмей, шын мәнінде жаңа нәрсе жасайтынын түсіндіреді. Монополиялар, негізін қалаушылар және болашақ туралы ойлау жайлы жазбалар.',
  'Dale Carnegie shares simple rules for talking to people, making a good impression and solving conflicts without arguments. One of the best-known books about communication.':
    'Дейл Карнеги адамдармен сөйлесудің, жақсы әсер қалдырудың және дауласпай қақтығыстарды шешудің қарапайым ережелерімен бөліседі. Қарым-қатынас туралы ең танымал кітаптардың бірі.',
  'A bear of very little brain, his friend Piglet and the other animals of the Hundred Acre Wood go looking for honey, hunt for Heffalumps and celebrate birthdays. Gentle stories for reading aloud.':
    'Басы үгіндіге толы аю, оның досы Торайжан және Жүз акр орманының басқа тұрғындары бал іздеп, Пілқұбыжықты аулап, туған күн тойлайды. Дауыстап оқуға арналған мейірімді әңгімелер.',
  'Pippi is nine, lives alone with a horse and a monkey and is the strongest girl in the world. Her neighbours Tommy and Annika discover that life next to Pippi is never boring.':
    'Пеппи тоғыз жаста, ол атпен және маймылмен жалғыз тұрады және әлемдегі ең күшті қыз. Оның көршілері Томми мен Анника Пеппидің қасында ешқашан жалықпайтынын біледі.',
  'A lonely boy lives with his grandfather at a forest outpost in the mountains and believes in the legend of the Horned Mother Deer. He dreams of turning into a fish and swimming to the white ship where his father may be.':
    'Жалғыз бала таудағы орман кордонында атасымен тұрады және Мүйізді марал ана туралы аңызға сенеді. Ол балыққа айналып, әкесі болуы мүмкін ақ кемеге дейін жүзіп жетуді армандайды.',
  'Young Paul Atreides moves with his family to the desert planet Arrakis, the only source of the most valuable substance in the universe. Betrayal forces him to survive among the desert people and discover his own destiny.':
    'Жас Пол Атрейдес отбасымен бірге Ғаламдағы ең құнды заттың жалғыз көзі - Арракис шөлді планетасына көшеді. Опасыздық оны шөл халқының арасында аман қалуға және өз тағдырын ашуға мәжбүр етеді.',
  'In his second year at Hogwarts Harry hears a mysterious voice in the walls, and students are found turned to stone. Harry, Ron and Hermione try to find out who has opened the legendary Chamber of Secrets.':
    'Хогвартстағы екінші жылында Гарри қабырғалардан жұмбақ дауыс естиді, ал оқушылар тасқа айналып табылады. Гарри, Рон және Гермиона аңызға айналған Құпия бөлмені кім ашқанын білуге тырысады.',
  'Nick Carraway moves next door to the mysterious millionaire Jay Gatsby, famous for his huge parties. Behind the glamour of the 1920s lies a story of love, ambition and the American dream.':
    'Ник Каррауэй үлкен кештерімен әйгілі жұмбақ миллионер Джей Гэтсбимен көрші болып қоныстанады. 1920 жылдардың жарқылының артында махаббат, атаққұмарлық және американ арманы туралы оқиға жатыр.',
  'Several noble families live through the Napoleonic wars in Russia. Battles, balls and quiet family scenes come together in a great novel about history, love and the meaning of life.':
    'Бірнеше ақсүйек әулет Ресейдегі Наполеон соғыстары дәуірін бастан кешеді. Шайқастар, балдар және тыныш отбасылық көріністер тарих, махаббат және өмірдің мәні туралы ұлы романға жиналады.',
  'Ten strangers are invited to a lonely island, and the host never arrives. One by one the guests begin to die, and they understand that the killer is one of them.':
    'Он бейтаныс адам оңаша аралға шақырылады, бірақ үй иесі келмейді. Қонақтар бірінен соң бірі өле бастайды және олар өлтірушінің өз араларында екенін түсінеді.',
  'Richard Dawkins looks at evolution from the point of view of genes. The book explains how cooperation and even kindness between animals can come from natural selection.':
    'Ричард Докинз эволюцияға гендер тұрғысынан қарайды. Кітап жануарлар арасындағы ынтымақтастық пен тіпті мейірімділік табиғи сұрыптаудан қалай туындауы мүмкін екенін түсіндіреді.',
  'Mary Beard tells how a small town on the Tiber became the centre of a huge empire. The book shows not only emperors and wars but also the everyday life of ordinary Romans.':
    'Мэри Бирд Тибр өзеніндегі шағын қаланың қалайша алып империяның орталығына айналғанын баяндайды. Кітапта тек императорлар мен соғыстар ғана емес, қарапайым римдіктердің күнделікті өмірі де бар.',
  'Eric Ries explains how to build a startup step by step: make a simple product, test it with real customers and learn quickly from the results instead of guessing.':
    'Эрик Рис стартапты қадам-қадаммен құруды түсіндіреді: қарапайым өнім жасап, оны нақты клиенттерде сынау және болжаудың орнына нәтижелерден тез үйрену.',
  'Benjamin Graham describes value investing: how to buy shares carefully, protect yourself from big losses and not follow the emotions of the market. A classic book about long-term investing.':
    'Бенджамин Грэхем құндылыққа негізделген инвестицияны сипаттайды: акцияларды абайлап сатып алу, үлкен шығындардан қорғану және нарықтың эмоцияларына ермеу. Ұзақ мерзімді инвестиция туралы классикалық кітап.',
};
