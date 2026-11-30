"""Synthetic eval set generator (seeded, no real people). Output: eval.jsonl
record = {loc, kind: person|address|neg|code, carrier, held, text, spans: [[start, end, PERSON|ADDRESS]]}
PERSON gold span = the bare name (no honorific, no Turkish case suffix).
"""
import json, random, re, uuid, base64, sys

R = random.Random(20261130)
W = str.split

GIVEN = {
 "TR": W("Ahmet Mehmet Mustafa Ali Hüseyin Hasan İbrahim İsmail Osman Yusuf Murat Ömer Ramazan Halil Süleyman Abdullah Mahmut Emre Burak Kerem Onur Tolga Serkan Volkan Çağlar Oğuz Ufuk Gökhan Tarık Fatma Ayşe Emine Hatice Zeynep Elif Meryem Şerife Zehra Sultan Hanife Merve Büşra Esra Kübra Özlem Gülşen Sevgi Tuğba Pınar Ceren Ebru Selin Nazlı İrem Şeyma Gizem Aslı Yasemin Dilek Nurcan Bengü Çiğdem Tuncay Ilgaz Berkay Nilüfer Sevda"),
 "EN": W("James John Robert Michael William David Richard Joseph Thomas Charles Christopher Daniel Matthew Anthony Donald Steven Paul Andrew Joshua Kenneth Kevin Brian George Timothy Mary Patricia Jennifer Linda Elizabeth Barbara Susan Jessica Sarah Karen Lisa Nancy Betty Margaret Sandra Ashley Kimberly Emily Donna Michelle Carol Amanda Melissa Deborah Stephanie Rebecca Laura Sharon Cynthia Kathleen Amy Shirley Anna Brenda Pamela Emma Nicole Helen Thaddeus Ignatius Percival Ottoline Clementine Winifred Barnaby Cordelia Leopold Rosalind"),
 "DE": W("Lukas Leon Finn Jonas Paul Elias Felix Maximilian Noah Ben Luis Moritz Jan Niklas Tim Julian Philipp Florian Tobias Sebastian Stefan Andreas Jürgen Wolfgang Klaus Günther Dieter Horst Manfred Uwe Heinz Rüdiger Detlef Eckhard Anna Lena Emma Mia Hannah Lea Sophie Marie Laura Julia Katharina Sabine Petra Monika Ursula Renate Brigitte Ingrid Gisela Heike Anja Birgit Silke Kerstin Franziska Friederike Annegret Hildegard Waltraud Mechthild"),
 "ES": W("Antonio José Manuel Francisco David Juan Javier Daniel Carlos Jesús Alejandro Miguel Rafael Pedro Pablo Sergio Fernando Jorge Luis Alberto Álvaro Adrián Diego Raúl Iván Rubén Enrique Óscar Ramón Vicente Andrés Joaquín Santiago Eduardo María Carmen Ana Isabel Teresa Josefa Cristina Laura Marta Lucía Elena Paula Sara Raquel Beatriz Rocío Mercedes Inmaculada Concepción Montserrat Nuria Silvia Patricia Irene Alba Noelia Encarnación Remedios Leocadia Eufrasio Baldomero Casimiro"),
 "JA": W("太郎 健太 翔太 大輔 拓也 直樹 和也 達也 哲也 亮 健 誠 剛 学 浩 隆 修 博 豊 勇気 大翔 蓮 悠真 陽翔 湊 颯太 一郎 次郎 健一 雄一 花子 美咲 愛 陽子 恵子 由美 直美 真由美 明美 久美子 裕子 京子 洋子 幸子 和子 節子 さくら 結衣 葵 凛 陽菜 美穂 千尋 麻衣 彩 優子 智子 香織 絵里 奈々 菜摘 瑞穂 紗希 七海 琴音"),
 "KO": W("민준 서준 도윤 예준 시우 하준 주원 지호 지후 준서 준우 현우 도현 지훈 건우 우진 선우 서진 민재 현준 연우 유준 정우 승우 승현 시윤 준혁 은우 지환 승민 서연 서윤 지우 서현 민서 하은 하윤 윤서 지유 지민 채원 수아 지아 지윤 은서 다은 예은 수빈 소율 예린 지원 소윤 유진 시은 채은 윤아 가은 서영 민지 예진 영수 영희 철수 미경 정숙 순자 경숙 말순 병철 춘자"),
 "HI": W("राहुल अमित राजेश सुरेश रमेश विजय संजय अजय मनोज अनिल सुनील दीपक अशोक विकास रोहित अर्जुन करण आदित्य विवेक गौरव नितिन सचिन मोहन कृष्ण राम श्याम हरीश महेश दिनेश प्रकाश प्रिया पूजा नेहा अंजलि सुनीता अनीता कविता सीमा रेखा गीता मीना रीना ममता सरिता किरण ज्योति दीपिका स्वाति श्वेता निधि रश्मि शालिनी वंदना अर्चना माधुरी लक्ष्मी सरस्वती पार्वती राधा मीरा तनुजा यशवंत भूपेंद्र त्रिलोचन चंद्रकांता"),
}
FAMILY = {
 "TR": W("Yılmaz Kaya Demir Şahin Çelik Yıldız Yıldırım Öztürk Aydın Özdemir Arslan Doğan Kılıç Aslan Çetin Kara Koç Kurt Özkan Şimşek Polat Korkmaz Özcan Çakır Erdoğan Yavuz Acar Şen Aktaş Güler Yalçın Güneş Bozkurt Bulut Keskin Ünal Turan Gül Özer Işık Kaplan Avcı Sarı Tekin Taş Köse Yüksel Ateş Aksoy Karataş Çiftçi Uçar Durmaz Altıntaş Sönmez Ertürk Karakaya Tunç Bayraktar Önal Gündoğdu Hacıoğlu Kocabaş Sezer Topaloğlu Zorlu Akbulut"),
 "EN": W("Smith Johnson Williams Brown Jones Miller Davis Wilson Anderson Taylor Moore Jackson Martin Lee Thompson White Harris Clark Lewis Robinson Walker Young Allen King Wright Scott Hill Green Adams Nelson Baker Hall Campbell Mitchell Carter Roberts Phillips Evans Turner Parker Collins Edwards Stewart Morris Murphy Cook Rogers Morgan Peterson Cooper Reed Bailey Bell Howard Ward Cox Richardson Wood Watson Brooks Bennett Gray Hughes Price Sanders Featherstonehaugh Abernathy Winterbourne Thistlewood Ravenscroft Holloway Pemberton Ashdown"),
 "DE": W("Müller Schmidt Schneider Fischer Weber Meyer Wagner Becker Schulz Hoffmann Schäfer Koch Bauer Richter Klein Wolf Schröder Neumann Schwarz Zimmermann Braun Krüger Hofmann Hartmann Lange Schmitt Werner Schmitz Krause Meier Lehmann Schmid Schulze Maier Köhler Herrmann König Walter Mayer Huber Kaiser Fuchs Peters Lang Scholz Möller Weiß Jung Hahn Schubert Vogel Friedrich Keller Frank Berger Winkler Roth Beck Lorenz Baumann Franke Albrecht Schuster Böhm Oberländer Hirschfeld Tiefenbacher"),
 "ES": W("García Rodríguez González Fernández López Martínez Sánchez Pérez Gómez Martín Jiménez Ruiz Hernández Díaz Moreno Muñoz Álvarez Romero Alonso Gutiérrez Navarro Torres Domínguez Vázquez Ramos Gil Ramírez Serrano Blanco Molina Morales Suárez Ortega Delgado Castro Ortiz Rubio Marín Sanz Núñez Iglesias Medina Garrido Cortés Castillo Santos Lozano Guerrero Cano Prieto Méndez Cruz Calvo Gallego Vidal León Márquez Herrera Peña Flores Cabrera Campos Vega Fuentes Carrasco Echeverría Zubizarreta Goikoetxea Villalobos"),
 "JA": W("佐藤 鈴木 高橋 田中 伊藤 渡辺 山本 中村 小林 加藤 吉田 山田 佐々木 山口 松本 井上 木村 林 斎藤 清水 山崎 森 池田 橋本 阿部 石川 山下 中島 石井 小川 前田 岡田 長谷川 藤田 後藤 近藤 村上 遠藤 青木 坂本 斉藤 福田 太田 西村 藤井 金子 岡本 藤原 三浦 中野 原田 松田 竹内 小野 田村 中山 和田 石田 森田 上田 五十嵐 長谷部 小笠原 勅使河原 東海林 御手洗"),
 "KO": W("김 이 박 최 정 강 조 윤 장 임 한 오 서 신 권 황 안 송 전 홍 유 고 문 양 손 배 백 허 남 심 노 하 곽 성 차 주 우 구 민 류 나 진 지 엄 채 원 천 방 공 현 함 변 염 여 추 도 소 석 선 설 마 길 연 위 표 명 기 반"),
 "HI": W("शर्मा वर्मा गुप्ता सिंह कुमार यादव पटेल शाह मेहता जोशी मिश्रा पांडे तिवारी दुबे त्रिपाठी चौहान राठौर ठाकुर अग्रवाल बंसल गोयल जैन खन्ना कपूर मल्होत्रा चोपड़ा अरोड़ा सक्सेना श्रीवास्तव सिन्हा चतुर्वेदी द्विवेदी शुक्ला बाजपेयी भट्ट नायर मेनन पिल्लई रेड्डी राव नायडू अय्यर देशमुख कुलकर्णी पाटिल जाधव पवार गायकवाड़ चव्हाण भोसले बनर्जी चटर्जी मुखर्जी घोष बोस दास सेन रॉय गिल सिद्धू बेदी ढिल्लों मान नेगी रावत बिष्ट"),
}
# "!" prefix = self-introduction trigger template -> always the plain full name
PROSE = {
 "TR": ["!Merhaba, adım {N}, hesabıma giriş yapamıyorum.", "Dün {N} ile toplantı yaptık ve deploy planını konuştuk.", "Bu ticket'ı {N} açmış, öncelik yüksek görünüyor.", "Müşteri temsilcisi {N} konuyu inceleyecek.", "{N} yarın izinli olduğu için review'u ben yapacağım.", "Raporu hazırlayan kişi {N}, lütfen ona sor.",
        "{G} gönderdiği log dosyasını inceler misin?", "Hata {G} bilgisayarında tekrar ediyor.", "Bu PR'ı {D} atar mısın?", "Faturayı {D} göndermeyi unutma.", "Onay {A} gelmeden merge etmeyelim.", "Şifre sıfırlama talebi {A} geldi."],
 "EN": ["!Hi, my name is {N} and I can't log into my account.", "Yesterday I met with {N} to discuss the deploy plan.", "This ticket was opened by {N}, looks high priority.", "Our account manager {N} will look into the issue.", "{N} is out tomorrow so I will do the review.", "Please ask {N} about the missing invoice.", "Can you draft a reply to {N} about the refund?"],
 "DE": ["!Hallo, ich heiße {N} und kann mich nicht anmelden.", "Gestern habe ich mit {N} über den Deploy-Plan gesprochen.", "Dieses Ticket wurde von {N} eröffnet und hat hohe Priorität.", "Unsere Kundenbetreuung, {N}, kümmert sich um das Problem.", "{N} ist morgen nicht da, deshalb mache ich das Review.", "Bitte frag {N} nach der fehlenden Rechnung.", "Kannst du eine Antwort an {N} wegen der Erstattung schreiben?"],
 "ES": ["!Hola, me llamo {N} y no puedo entrar en mi cuenta.", "Ayer me reuní con {N} para hablar del plan de despliegue.", "Este ticket lo abrió {N} y parece de alta prioridad.", "Nuestra gestora de cuentas {N} revisará el problema.", "{N} no está mañana, así que haré yo la revisión.", "Por favor pregunta a {N} por la factura que falta.", "¿Puedes redactar una respuesta para {N} sobre el reembolso?"],
 "JA": ["!こんにちは、私は{N}です。アカウントにログインできません。", "昨日{N}とデプロイ計画について打ち合わせをしました。", "このチケットは{N}が起票しました。優先度は高いです。", "担当の{N}がこの問題を確認します。", "{N}は明日休みなので、私がレビューします。", "請求書の件は{N}に聞いてください。", "返金について{N}への返信を下書きしてくれますか。"],
 "KO": ["!안녕하세요, 제 이름은 {N}입니다. 계정에 로그인할 수 없습니다.", "어제 {N}에게 배포 계획을 설명했습니다.", "이 티켓은 {N}의 요청으로 등록되었고 우선순위가 높습니다.", "담당자 {N}에게 문의해 주세요.", "{N}도 내일 회의에 참석합니다.", "누락된 청구서는 {N}에게 물어보세요.", "환불 건으로 {N}한테 보낼 답장을 작성해 줄래요?"],
 "HI": ["!नमस्ते, मेरा नाम {N} है और मैं अपने खाते में लॉगिन नहीं कर पा रहा हूँ।", "कल मैंने {N} के साथ डिप्लॉय योजना पर चर्चा की।", "यह टिकट {N} ने खोला है और प्राथमिकता अधिक है।", "हमारे खाता प्रबंधक {N} इस समस्या को देखेंगे।", "{N} कल छुट्टी पर हैं इसलिए रिव्यू मैं करूँगा।", "कृपया गायब बिल के बारे में {N} से पूछें।", "क्या आप रिफंड के बारे में {N} को जवाब लिख सकते हैं?"],
}
COMMENT = {
 "TR": ["# TODO: {N} bu fonksiyonu yeniden yazacak", "// {N} tarafından eklendi, dokunmayın"],
 "EN": ["# TODO: {N} will rewrite this function", "// added by {N}, do not touch"],
 "DE": ["# TODO: {N} schreibt diese Funktion neu", "// von {N} hinzugefügt, nicht anfassen"],
 "ES": ["# TODO: {N} reescribirá esta función", "// añadido por {N}, no tocar"],
 "JA": ["# TODO: {N}がこの関数を書き直す", "// {N}が追加、触らないこと"],
 "KO": ["# TODO: {N}에게 이 함수 재작성 요청", "// {N}의 추가분, 수정 금지"],
 "HI": ["# TODO: {N} इस फ़ंक्शन को दोबारा लिखेंगे", "// {N} द्वारा जोड़ा गया, न छुएँ"],
}
COMMIT = {
 "TR": ["fix(auth): {N} tarafından bildirilen oturum hatası düzeltildi", "docs: {N} için kurulum notları eklendi"],
 "EN": ["fix(auth): session bug reported by {N}", "docs: add setup notes for {N}"],
 "DE": ["fix(auth): von {N} gemeldeter Session-Fehler behoben", "docs: Installationshinweise für {N} ergänzt"],
 "ES": ["fix(auth): corregido el error de sesión reportado por {N}", "docs: notas de instalación para {N}"],
 "JA": ["fix(auth): {N}から報告されたセッション不具合を修正", "docs: {N}向けのセットアップ手順を追加"],
 "KO": ["fix(auth): {N}의 제보로 세션 버그 수정", "docs: {N}에게 전달할 설치 문서 추가"],
 "HI": ["fix(auth): {N} द्वारा बताई गई सेशन त्रुटि ठीक की", "docs: {N} के लिए सेटअप नोट्स जोड़े"],
}
STRUCT = {  # language-neutral carriers, always the plain full name
 "json": '{{"level":"info","ts":"2026-03-14T09:12:44Z","msg":"profile updated","customer_name":"{N}","id":{n}}}',
 "email": "From: {N} <user{n}@example.com>\nSubject: Re: #{n}",
 "csv": "{n},{N},premium,2026-03-14,active",
}

def tr_suffix(word, case):
    low = word.lower()
    last = [c for c in low if c in "aıoueiöü"][-1]
    back, ends_v = last in "aıou", low[-1] in "aıoueiöü"
    if case == "G":
        return "'" + ("n" if ends_v else "") + {"a": "ın", "ı": "ın", "o": "un", "u": "un", "e": "in", "i": "in", "ö": "ün", "ü": "ün"}[last]
    if case == "D":
        return "'" + ("y" if ends_v else "") + ("a" if back else "e")
    return "'" + ("t" if low[-1] in "çfhkpsşt" else "d") + ("an" if back else "en")

def name_form(loc, g, f, plain):
    """-> (prefix, core, suffix); gold span = core."""
    full = f + g if loc in ("JA", "KO") else g + " " + f
    k = R.random()
    if plain or k < 0.5:
        return "", full, ""
    if k < 0.7:  # single name
        return "", (f if loc in ("JA", "KO") and False else g if loc not in ("JA",) else f), ""
    if loc == "TR": return "", g, R.choice([" Bey", " Hanım"])
    if loc == "EN": return R.choice(["Mr. ", "Ms. ", "Dr. "]), f, ""
    if loc == "DE": return R.choice(["Herr ", "Frau "]), f, ""
    if loc == "ES": return R.choice(["Sr. ", "Sra. "]), f, ""
    if loc == "JA": return "", R.choice([f, full]), R.choice(["さん", "様"])
    if loc == "KO": return "", full, R.choice(["님", " 님", "씨", " 씨"])
    return R.choice([("श्री ", g + " " + f, ""), ("श्रीमती ", g + " " + f, ""), ("", f, " जी")])

def fill(tpl, marker, pre, core, suf, **kw):
    head, tail = tpl.split(marker, 1)
    head, tail = head.format(**kw) if kw else head, tail.format(**kw) if kw else tail
    start = len(head) + len(pre)
    return head + pre + core + suf + tail, [start, start + len(core)]

def split_names(names):
    n = names[:]; R.shuffle(n); k = int(len(n) * 0.3)
    return n[k:], n[:k]  # seen, held-out (30%)

def persons(loc, n_out):
    gs, gh = split_names(GIVEN[loc]); fs, fh = split_names(FAMILY[loc])
    out = []
    while len(out) < n_out:
        held = R.random() < 0.3
        g, f = R.choice(gh if held else gs), R.choice(fh if held else fs)
        c = R.choices(["prose", "comment", "commit", "json", "email", "csv"], [50, 10, 10, 10, 10, 10])[0]
        n = R.randint(1000, 9999)
        if c in STRUCT:
            pre, core, suf = name_form(loc, g, f, True)
            text, span = fill(STRUCT[c], "{N}", pre, core, suf, n=n)
        else:
            tpl = R.choice({"prose": PROSE, "comment": COMMENT, "commit": COMMIT}[c][loc])
            plain = tpl.startswith("!"); tpl = tpl.lstrip("!")
            m = re.search(r"\{([NGDA])\}", tpl).group(1)
            if m == "N":
                pre, core, suf = name_form(loc, g, f, plain)
                if loc == "TR" and suf: c += "+honorific"
            else:  # Turkish case-suffixed forms
                core = R.choice([g, g + " " + f]); hon = R.choice(["", "", " Bey", " Hanım"]) if core == g else ""
                pre, suf = "", hon + tr_suffix((core + hon).split()[-1], m); c += "+suffix"
            text, span = fill(tpl, "{" + m + "}", pre, core, suf)
        assert text[span[0]:span[1]] == core
        out.append(dict(loc=loc, kind="person", carrier=c, held=held, text=text, spans=[span + ["PERSON"]]))
    return out

def address(loc):
    r, c = R.randint, R.choice
    if loc == "TR":
        i, il, pk = c([("Kadıköy", "İstanbul", "34710"), ("Çankaya", "Ankara", "06690"), ("Bornova", "İzmir", "35040"), ("Nilüfer", "Bursa", "16110"), ("Muratpaşa", "Antalya", "07160"), ("Seyhan", "Adana", "01120")])
        return f"{c(W('Atatürk Cumhuriyet Fatih Yenişehir Bahçelievler Çamlık Karşıyaka Gültepe'))} Mahallesi, {c(W('Gül Lale Menekşe Çınar Akasya Zambak Papatya Ihlamur'))} Sokak No: {r(1,120)} Daire {r(1,24)}, {pk} {i}/{il}"
    if loc == "EN":
        ci, st, z = c([("Springfield", "IL", "62704"), ("Portland", "OR", "97205"), ("Austin", "TX", "78701"), ("Madison", "WI", "53703"), ("Raleigh", "NC", "27601"), ("Denver", "CO", "80202")])
        return f"{r(10,9999)} {c(W('Maple Oak Cedar Elm Washington Lincoln Sunset Highland'))} {c(W('Street Avenue Road Lane'))}, Apt {r(1,40)}{c('ABCD')}, {ci}, {st} {z}"
    if loc == "DE":
        return f"{c(['Hauptstraße','Bahnhofstraße','Gartenweg','Schillerstraße','Lindenallee','Am Mühlbach','Goethestraße','Kirchgasse'])} {r(1,180)}, {c(['80331 München','10115 Berlin','20095 Hamburg','50667 Köln','70173 Stuttgart','04109 Leipzig'])}"
    if loc == "ES":
        return f"{c(['Calle','Avenida'])} {c(['Mayor','de Alcalá','del Carmen','San Juan','de la Paz','Real','Nueva','del Sol'])} {r(1,140)}, {r(1,9)}º {c('ABCD')}, {c(['28013 Madrid','08002 Barcelona','41001 Sevilla','46001 Valencia','48001 Bilbao','50001 Zaragoza'])}"
    if loc == "JA":
        return f"〒{r(100,999)}-{r(0,9999):04d} {c(['東京都渋谷区神南','大阪府大阪市北区梅田','神奈川県横浜市西区みなとみらい','愛知県名古屋市中区栄','福岡県福岡市博多区博多駅前','北海道札幌市中央区大通西'])}{r(1,5)}丁目{r(1,30)}-{r(1,20)}"
    if loc == "KO":
        return f"{c(['서울특별시 강남구 테헤란로','서울특별시 마포구 월드컵북로','부산광역시 해운대구 센텀중앙로','대구광역시 수성구 동대구로','인천광역시 연수구 송도과학로','경기도 성남시 분당구 판교역로'])} {r(1,400)}, {r(101,120)}동 {r(101,2504)}호"
    return f"मकान नंबर {r(1,300)}, {c(['गांधी नगर','नेहरू कॉलोनी','शास्त्री नगर','इंदिरा नगर','सुभाष मार्ग','तिलक रोड'])}, सेक्टर {r(1,60)}, {c(['जयपुर, राजस्थान 302015','लखनऊ, उत्तर प्रदेश 226010','भोपाल, मध्य प्रदेश 462011','पटना, बिहार 800001','इंदौर, मध्य प्रदेश 452001','नागपुर, महाराष्ट्र 440010'])}"

ADDR_PROSE = {
 "TR": ["Kargoyu şu adrese gönderin: {A}", "Yeni ev adresim {A} olarak güncellensin."],
 "EN": ["Please ship the order to {A}.", "My new home address is {A}, please update it."],
 "DE": ["Bitte senden Sie die Bestellung an {A}.", "Meine neue Adresse lautet {A}, bitte aktualisieren."],
 "ES": ["Por favor envíen el pedido a {A}.", "Mi nueva dirección es {A}, actualícenla."],
 "JA": ["注文は{A}に送ってください。", "新しい住所は{A}です。更新をお願いします。"],
 "KO": ["주문은 {A}로 보내 주세요.", "새 주소는 {A}입니다. 변경 부탁드립니다."],
 "HI": ["कृपया ऑर्डर इस पते पर भेजें: {A}", "मेरा नया पता {A} है, कृपया अपडेट करें।"],
}
ADDR_STRUCT = ['{{"event":"order_created","order_id":{n},"shipping_address":"{A}"}}', '{n},"{A}",express,2026-03-14', "Delivery-Address: {A}\nOrder: #{n}"]

def addresses(loc, n_out):
    out = []
    for _ in range(n_out):
        tpl = R.choice(ADDR_PROSE[loc] * 3 + ADDR_STRUCT); a = address(loc)
        text, span = fill(tpl, "{A}", "", a, "", n=R.randint(1000, 9999))
        out.append(dict(loc=loc, kind="address", carrier="addr", held=False, text=text, spans=[span + ["ADDRESS"]]))
    return out

TECH = W("React Django Kafka Rust Kubernetes Postgres Redis Docker Terraform Grafana Jenkins Spring Flask Laravel Vue Angular Svelte MongoDB Elasticsearch Nginx Python Go Swift Kotlin Ruby Celery Prometheus Vite Webpack Tailwind")
FUNCS = W("getUserById parse_config handleSubmit NewClient validateToken fetchOrders render_template buildIndex onMessage retryWithBackoff load_settings createSession")
CITY = {"TR": W("İstanbul Ankara İzmir Bursa Antalya Trabzon"), "EN": W("London Boston Chicago Seattle Dublin Toronto"), "DE": W("Berlin München Hamburg Frankfurt Dresden Köln"), "ES": W("Madrid Barcelona Sevilla Valencia Bilbao Málaga"), "JA": W("東京 大阪 名古屋 福岡 札幌 京都"), "KO": W("서울 부산 대구 인천 광주 대전"), "HI": W("दिल्ली मुंबई जयपुर लखनऊ पुणे भोपाल")}
NEG = {
 "TR": ["{T} sürümünü yükselttikten sonra build kırıldı.", "{T} ile {U} arasındaki bağlantı zaman aşımına uğruyor.", "{F} fonksiyonu null dönüyor, kontrol eder misin?", "Yeni veri merkezi {C} bölgesinde açılacak.", "{C} ofisindeki sunucular dün yeniden başlatıldı.", "Pazartesi Sabah Toplantısı Notları: {T} Geçişi Ertelendi."],
 "EN": ["After upgrading {T} the build broke.", "The connection between {T} and {U} keeps timing out.", "The {F} function returns null, can you check?", "The new data center will open in the {C} region.", "Servers in the {C} office were restarted yesterday.", "Monday Standup Notes: The {T} Migration Was Postponed."],
 "DE": ["Nach dem Upgrade von {T} ist der Build kaputt.", "Die Verbindung zwischen {T} und {U} läuft in einen Timeout.", "Die Funktion {F} gibt null zurück, kannst du nachsehen?", "Das neue Rechenzentrum wird in der Region {C} eröffnet.", "Die Server im Büro {C} wurden gestern neu gestartet.", "Notizen zum Montagsmeeting: Die Migration auf {T} wurde verschoben."],
 "ES": ["Después de actualizar {T} la compilación falló.", "La conexión entre {T} y {U} agota el tiempo de espera.", "La función {F} devuelve null, ¿puedes revisarla?", "El nuevo centro de datos abrirá en la región de {C}.", "Los servidores de la oficina de {C} se reiniciaron ayer.", "Notas de la Reunión del Lunes: La Migración a {T} Se Pospuso."],
 "JA": ["{T}をアップグレードした後、ビルドが壊れました。", "{T}と{U}の間の接続がタイムアウトします。", "{F}関数がnullを返します。確認してもらえますか。", "新しいデータセンターは{C}リージョンに開設されます。", "{C}オフィスのサーバーは昨日再起動されました。", "月曜定例メモ：{T}への移行は延期されました。"],
 "KO": ["{T} 업그레이드 후 빌드가 깨졌습니다.", "{T}와 {U} 사이의 연결이 타임아웃됩니다.", "{F} 함수가 null을 반환합니다. 확인해 주시겠어요?", "새 데이터 센터는 {C} 리전에 개설됩니다.", "{C} 사무실 서버는 어제 재시작되었습니다.", "월요일 정기 회의 메모: {T} 마이그레이션이 연기되었습니다."],
 "HI": ["{T} को अपग्रेड करने के बाद बिल्ड टूट गया।", "{T} और {U} के बीच कनेक्शन टाइमआउट हो रहा है।", "{F} फ़ंक्शन null लौटा रहा है, क्या आप देख सकते हैं?", "नया डेटा सेंटर {C} क्षेत्र में खुलेगा।", "{C} कार्यालय के सर्वर कल रीस्टार्ट किए गए।", "सोमवार बैठक नोट्स: {T} माइग्रेशन स्थगित कर दिया गया।"],
}
AMBIG = {  # common words that are also names, used as ordinary words
 "TR": ["Deniz bugün çok dalgalı, vapur seferleri iptal.", "Can sıkıntısından yeni bir script yazdım.", "Güneş batmadan önce deploy bitmeli.", "Yağmur yüzünden internet kesildi.", "Barış görüşmeleri haberlerde yer aldı.", "Umut her zaman vardır, test yeniden koşulsun.", "Kaya gibi sağlam bir altyapı kurduk.", "Demir fiyatları bu ay yükseldi.", "Çelik kasalı sunucu rafı sipariş edildi.", "Yıldız sayısı GitHub'da bini geçti.", "Aslan payını cache katmanı alıyor.", "Kurt gibi açım, öğle arası verelim."],
 "EN": ["Will this build pass on the first try?", "May is the deadline month for the migration.", "Rose bushes need pruning before the frost.", "Angel investors funded the seed round.", "Mark the task as done when the tests pass.", "Grace period for the license expires Friday.", "Bill the customer after the trial ends.", "Hope is not a strategy for capacity planning.", "Baker's dozen of flaky tests remain.", "Young clusters need more warm-up time.", "King-size payloads are rejected by the gateway.", "Cook the dataset before loading it."],
 "DE": ["Der Wolf wurde gestern im Wald gesichtet.", "Braun ist die Farbe des neuen Themes.", "Der Kaiser von China ist ein bekanntes Märchen.", "Der Koch empfiehlt heute die Suppe.", "Ein Fuchs lief über den Parkplatz.", "Der Vogel sitzt auf dem Fenster des Serverraums.", "Klein anfangen und dann skalieren.", "Der Bauer erntet im Herbst.", "Jung und Alt nutzen die App.", "Der König der Löwen läuft im Kino.", "Schwarz auf Weiß steht es im Log.", "Der Schuster bleibt bei seinen Leisten."],
 "ES": ["Rosa es el color del botón principal.", "El ángel de la guarda es una tradición antigua.", "Dolores de cabeza por culpa del despliegue.", "El pilar del sistema es la cola de mensajes.", "La cruz roja del icono indica un error.", "Las flores del jardín ya brotaron.", "El castillo de pruebas se derrumbó.", "La vega del río se inundó.", "Blanco sobre negro se lee mejor.", "El león es el logo del proyecto.", "Los campos del formulario están vacíos.", "Las iglesias del pueblo cierran a las ocho."],
 "JA": ["林の中を歩くと気持ちがいい。", "森が深くて電波が届かない。", "愛は大切だとよく言われる。", "葵の花が庭に咲いた。", "さくらが咲いたので花見に行こう。", "小川が静かに流れている。", "石川を渡る橋が工事中です。", "松本城は長野県の観光名所です。", "誠の心で対応する。", "勇気を出して本番にデプロイした。", "蓮の花が池に浮かんでいる。", "凛とした空気の朝だった。"],
 "KO": ["하늘이 맑아서 기분이 좋다.", "이슬이 풀잎에 맺혔다.", "보람 있는 하루를 보냈다.", "나라 경제가 회복되고 있다.", "한 번 더 테스트를 돌려 보자.", "정 많은 동네라서 살기 좋다.", "지혜가 필요한 순간이다.", "은혜를 잊지 않겠다.", "소망을 담아 릴리스 노트를 썼다.", "사랑은 모든 것을 이긴다.", "별이 빛나는 밤에 배포했다.", "문 앞에 택배가 도착했다."],
 "HI": ["सूरज की पहली किरण खिड़की से आ रही है।", "कमरे में प्रकाश बहुत तेज है।", "दीये की ज्योति जल रही है।", "मंदिर में पूजा कल सुबह होगी।", "इस मैच में विजय हमारी होगी।", "आकाश में बादल छाए हैं।", "गीता एक प्राचीन ग्रंथ है।", "नदी की सीमा पर पुल बन रहा है।", "देश का विकास तेज़ी से हो रहा है।", "कविता लिखना एक कला है।", "रेखा सीधी खींचो और ग्राफ बनाओ।", "आशा है कि टेस्ट पास हो जाएगा।"],
}
NEG_WRAP = ["{S}", "{S}", "# {S}", "// {S}", "chore(ci): {S}", '{{"level":"warn","id":{n},"msg":"{S}"}}', "{n},{S},open"]

def negatives(loc, n_out):
    seen = {}
    while len(seen) < n_out:
        amb = R.random() < 0.25
        s = R.choice(AMBIG[loc]) if amb else R.choice(NEG[loc]).format(T=R.choice(TECH), U=R.choice(TECH), F=R.choice(FUNCS), C=R.choice(CITY[loc]))
        text = R.choice(NEG_WRAP).format(S=s, n=R.randint(1000, 9999))
        seen[text] = dict(loc=loc, kind="neg", carrier="ambig" if amb else "tech", held=False, text=text, spans=[])
    return list(seen.values())

def code_negs(n_out):
    b64 = lambda k: base64.b64encode(R.randbytes(k)).decode()
    hexs = lambda k: R.randbytes(k).hex()
    pk = lambda: R.choice(W("lodash react-dom serde tokio left-pad chalk axios numpy hyper regex"))
    gens = [
        lambda: f'"resolved": "https://registry.npmjs.org/{pk()}/-/{pk()}-{R.randint(0,9)}.{R.randint(0,30)}.{R.randint(0,9)}.tgz", "integrity": "sha512-{b64(64)}"',
        lambda: f'name = "{pk()}"\nversion = "{R.randint(0,3)}.{R.randint(0,99)}.{R.randint(0,9)}"\nchecksum = "{hexs(32)}"',
        lambda: f"request_id={uuid.UUID(int=R.getrandbits(128))} trace={uuid.UUID(int=R.getrandbits(128))} span={hexs(8)}",
        lambda: "!function(e,t){var n=e." + hexs(2) + ",r=t(" + str(R.randint(1, 99)) + ");n&&r.d(t,{a:function(){return o}});for(var i=0;i<n.length;i++)r[i]=n[i]^" + str(R.randint(1, 255)) + "}(window,__webpack_require__);",
        lambda: f"{pk()}=={R.randint(0,9)}.{R.randint(0,30)}.{R.randint(0,9)} --hash=sha256:{hexs(32)}",
    ]
    return [dict(loc="CODE", kind="code", carrier="code", held=False, text=R.choice(gens)(), spans=[]) for _ in range(n_out)]

if __name__ == "__main__":
    recs = []
    for loc in GIVEN:
        assert len(set(GIVEN[loc])) >= 60 and len(set(FAMILY[loc])) >= 60, (loc, len(set(GIVEN[loc])), len(set(FAMILY[loc])))
        recs += persons(loc, 320) + addresses(loc, 110) + negatives(loc, 300)
    recs += code_negs(300)
    for r in recs:
        for s, e, _ in r["spans"]: assert 0 <= s < e <= len(r["text"])
    with open(sys.argv[1] if len(sys.argv) > 1 else "eval.jsonl", "w", encoding="utf-8") as fh:
        for r in recs: fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    from collections import Counter
    print("eval set:", dict(sorted(Counter((r["loc"], r["kind"]) for r in recs).items())))
