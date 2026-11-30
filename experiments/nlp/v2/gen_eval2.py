"""Synthetic sets v2 (seeded, no real people): disjoint train / dev / test / test2.
Disjoint across splits: name pools, sentence templates, structured carriers, tech terms, function names, cities, street parts.
usage: gen_eval2.py <split> <out.jsonl> [n_person n_neg n_addr n_code]
record = {loc, kind: person|address|neg|code, carrier, text, spans: [[start, end, PERSON|ADDRESS]]}
PERSON gold span = bare name (no honorific, no Turkish case suffix). HI = Devanagari (70%) + romanised (30%).
"""
import base64, json, os, random, re, sys, uuid
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import gen_eval as G1  # reuse spike-1 name pools, tr_suffix, AMBIG sentences

W = str.split
SPLITS = ["train", "dev", "test", "test2"]
FRAC = {"train": (0.0, 0.3), "dev": (0.3, 0.5), "test": (0.5, 0.8), "test2": (0.8, 1.0)}
LOCS = ["TR", "EN", "DE", "ES", "JA", "KO", "HI"]

def part(items, split, salt=""):
    """Deterministic disjoint partition of a pool into the four splits."""
    xs = sorted(set(items)); random.Random("part" + salt).shuffle(xs)
    a, b = FRAC[split]; return xs[int(len(xs) * a):int(len(xs) * b)]

GIVEN_X = {
 "TR": "Barış Cem Deniz Eren Furkan Hakan Kaan Levent Mert Nihat Okan Rıza Sinan Taylan Umut Vedat Yiğit Zafer Alper Batuhan Cihan Doruk Ege Fikret Görkem Arda Bora Koray Selim Ayten Belgin Canan Derya Ece Filiz Gamze Hande Işıl Jale Lale Melek Nur Oya Pelin Rana Sibel Tülay Ülkü Yeliz Zerrin Aylin Burcu Damla Eda Feride Gonca Hülya İpek Nesrin Songül",
 "EN": "Oliver Henry Jack Samuel Benjamin Ethan Nathan Ryan Jacob Aaron Adam Peter Patrick Sean Trevor Graham Nigel Colin Derek Howard Leonard Vincent Walter Arthur Olivia Sophia Isabella Charlotte Amelia Harper Evelyn Abigail Megan Hannah Rachel Victoria Natalie Samantha Catherine Diane Joyce Gloria Judith Heather Teresa Beverly Denise Marilyn",
 "DE": "Matthias Christian Markus Thomas Michael Martin Bernd Ralf Holger Torsten Rainer Volker Gerhard Helmut Werner Karl Friedrich Hans Otto Emil Anton Jakob Christina Claudia Susanne Martina Stefanie Nicole Andrea Barbara Elke Karin Angelika Gabriele Marion Ute Doris Bärbel Greta Frieda Ida Clara Charlotte Johanna Luisa Paula",
 "ES": "Ignacio Gonzalo Marcos Hugo Mario Emilio Julio Tomás Agustín Felipe Esteban Guillermo Ricardo Víctor Roberto Ernesto Arturo Gabriel Nicolás Mateo Lorenzo Salvador Rodrigo Julián Pilar Dolores Rosario Manuela Antonia Francisca Catalina Victoria Esperanza Amparo Consuelo Lourdes Susana Verónica Natalia Alicia Clara Daniela Valentina Carolina Gabriela Adriana Lorena Mónica Eva Julia",
 "JA": "翔 大樹 智也 優太 康介 慎太郎 恭平 祐介 俊介 雅人 正樹 秀樹 浩二 健二 義男 茂 清 勝 進 稔 実 弘 武 昭 美香 理恵 真理子 由紀 沙織 麻美 友美 恵美 裕美 典子 悦子 弘子 良子 文子 美紀 亜希子 早苗 千春 舞 遥 美月 楓 莉子 心愛 芽依 琴美",
 "KO": "성민 재현 동현 태현 상훈 성호 영호 진우 민수 정훈 재영 상민 경민 태윤 동욱 형준 기현 종민 세준 한결 은지 수진 지영 혜진 미영 은정 현정 수연 보람 나연 다현 소영 지현 유나 혜원 민아 수현 예지 아름 슬기 태희 경희 미숙 영자 옥순 명숙 정희 숙자 상철 광수",
 "HI": "अभिषेक आकाश अंकित आशीष भरत चेतन धीरज गिरीश हेमंत जितेंद्र कमल ललित मयंक नरेश पंकज राकेश सौरभ तरुण उमेश वरुण योगेश नवीन प्रदीप सतीश अंकिता भावना चित्रा दिव्या गरिमा हेमा ईशा जया कोमल लता मनीषा नंदिनी पल्लवी रचना साक्षी तृप्ति उषा वर्षा यामिनी शिल्पा सोनल रितु पायल मोनिका",
}
FAMILY_X = {
 "TR": "Akın Balcı Coşkun Dinç Ekinci Fidan Görgülü Güven Hazar İnan Karaca Limoncu Metin Narin Oral Öner Parlak Sağlam Tan Uysal Vural Yaman Zengin Bilgin Candan Duman Genç Kalkan Mutlu Özgür Soylu Toprak Uzun Akgül Bayram Çınar Demirci Erdem Günay Karaman Oktay Sevim Tuna",
 "EN": "Foster Sullivan Wallace Fisher Hamilton Griffin Hayes Myers Ford Hawkins Gibson Ellis Stevens Murray Marshall Owens Harrison McDonald Kennedy Wells Dixon Porter Hunter Hicks Crawford Boyd Mason Warren Spencer Gardner Payne Pierce Berry Matthews Arnold Willis Watkins Olson Carroll Duncan Snyder Hart Cunningham Bradley Lane Andrews Fox Riley Armstrong Carpenter Weaver Greene Lawrence Elliott Sims Austin Kelley Franklin Lawson",
 "DE": "Busch Seidel Kühn Pohl Horn Brandt Haas Schreiber Graf Dietrich Ziegler Kuhn Pfeiffer Engel Sommer Ludwig Jäger Hauser Sauer Bergmann Günther Voigt Ernst Stein Lindner Kraus Böttcher Heinrich Seifert Marx Hübner Kremer Thiele Barth Nowak Bender Vetter Reuter Ulrich Wendt Steiner Mohr Riedel Krebs Fiedler Ritter",
 "ES": "Pascual Santana Hidalgo Montero Ibáñez Giménez Ferrer Durán Benítez Mora Arias Vargas Carmona Crespo Román Pastor Soto Sáez Velasco Soler Moya Parra Bravo Gallardo Rojas Pardo Merino Franco Espinosa Izquierdo Lara Rivas Silva Rivera Casado Arroyo Redondo Camacho Rey Otero Luque Galán Quintero Mendoza Aguilar Salazar Paredes Zamora",
 "JA": "菊地 木下 野口 新井 渡部 桜井 野村 松井 千葉 菅原 岩崎 久保 佐野 杉山 大野 丸山 今井 高田 河野 藤本 武田 上野 増田 小山 平野 大塚 千田 村田 工藤 横山 宮崎 内田 高木 安藤 谷口 大橋 西田 川口 柴田 酒井 宮本 島田 樋口 永井 水野 関 浜田 服部 古川 星野",
 "KO": "봉 탁 옥 육 인 제 모 태 편 빈 예 경 금 어 은 용 국 맹 피 남궁 황보 제갈 독고 사공",
 "HI": "अहूजा बजाज भाटिया चड्ढा डोगरा गहलोत गर्ग गोस्वामी खुराना कोहली लाल महाजन नागर ओबेरॉय परमार राणा सहगल सेठी सूद तोमर उपाध्याय वालिया विश्वकर्मा झा ठाकरे सोलंकी शेखावत राजपूत प्रजापति मौर्य कुशवाहा निगम माथुर भार्गव दीक्षित अवस्थी पाठक त्यागी डबराल",
}
HI_LAT_G = "Rahul Amit Rajesh Suresh Ramesh Vijay Sanjay Ajay Manoj Anil Sunil Deepak Ashok Vikas Rohit Arjun Karan Aditya Vivek Gaurav Nitin Sachin Mohan Harish Mahesh Dinesh Prakash Priya Pooja Neha Anjali Sunita Anita Kavita Seema Rekha Geeta Meena Reena Mamta Sarita Kiran Jyoti Deepika Swati Shweta Nidhi Rashmi Shalini Vandana Archana Madhuri Lakshmi Abhishek Akash Ankit Ashish Bharat Chetan Dheeraj Girish Hemant Jitendra Kamal Lalit Mayank Naresh Pankaj Rakesh Saurabh Tarun Umesh Varun Yogesh Naveen Pradeep Satish Ankita Bhavna Chitra Divya Garima Isha Jaya Komal Manisha Nandini Pallavi Rachna Sakshi Tripti Usha Varsha Shilpa Sonal Ritu Payal"
HI_LAT_F = "Sharma Verma Gupta Singh Kumar Yadav Patel Shah Mehta Joshi Mishra Pandey Tiwari Dubey Tripathi Chauhan Rathore Thakur Agarwal Bansal Goyal Jain Khanna Kapoor Malhotra Chopra Arora Saxena Srivastava Sinha Chaturvedi Dwivedi Shukla Bajpai Bhatt Nair Menon Pillai Reddy Rao Naidu Iyer Deshmukh Kulkarni Patil Jadhav Pawar Gaikwad Chavan Bhosale Banerjee Chatterjee Mukherjee Ghosh Bose Das Sen Roy Gill Sidhu Bedi Dhillon Negi Rawat Bisht Ahuja Bajaj Bhatia Chadha Dogra Gehlot Garg Goswami Khurana Kohli Mahajan Oberoi Parmar Rana Sehgal Sethi Sood Tomar Upadhyay Walia Jha Solanki Shekhawat Rajput Prajapati Maurya Nigam Mathur Bhargava Dixit Awasthi Pathak Tyagi"

def names(loc, split):
    if loc == "HI_LAT": return part(W(HI_LAT_G), split, "g"), part(W(HI_LAT_F), split, "f")
    g = set(G1.GIVEN[loc]) | set(W(GIVEN_X[loc])); f = (set(G1.FAMILY[loc]) | set(W(FAMILY_X[loc]))) - g
    return part(g, split, "g" + loc), part(f, split, "f" + loc)

# ---- templates: T[split][loc] = (prose, comment, commit, neg, addr). "!" = self-introduction (always plain full name).
# TR prose may use {G}/{D}/{A} (genitive/dative/ablative suffixed forms). HI "lat" = romanised Hindi prose.
T = {
"train": {
 "TR": (["!Selam, ben {N}, siparişim hâlâ gelmedi.", "{N} geçen hafta bu modülü baştan yazdı.", "Bu konuyu {N} ile konuşmamız lazım.", "Toplantı notlarını {N} paylaşacak.", "Sunucu erişimini {N} istemişti, hatırlıyor musun?", "{G} önerdiği çözüm işe yaradı.", "Erişim iznini {D} verdim.", "Bu bilgi {A} öğrenildi."],
        ["// NOT: {N} burayı optimize edecek", "# {N} istedi diye geçici olarak kapatıldı"], ["feat(api): {N} için dışa aktarma ucu eklendi", "revert: {N} isteğiyle önceki sürüme dönüldü"],
        ["{T} kurulumu sırasında bağımlılık hatası aldık.", "{T} yerine {U} kullanmayı düşünüyoruz.", "{F} çağrısı çok yavaş çalışıyor.", "{C} şubesindeki yazıcı yine bozuldu.", "Haftalık Durum Raporu: {T} Entegrasyonu Tamamlandı."],
        ["Teslimat adresi: {A}", "Fatura {A} adresine kesilecek."]),
 "EN": (["!Hello, I'm {N} and my order still hasn't arrived.", "{N} rewrote this module from scratch last week.", "We need to talk to {N} about this.", "The meeting notes will be shared by {N}.", "It was {N} who requested server access, remember?", "I forwarded the contract to {N} this morning."],
        ["// NOTE: {N} will optimise this part", "# temporarily disabled because {N} asked"], ["feat(api): add export endpoint for {N}", "revert: roll back as requested by {N}"],
        ["We hit a dependency error while installing {T}.", "We are thinking of using {U} instead of {T}.", "The {F} call is running very slowly.", "The printer at the {C} branch broke again.", "Weekly Status Report: {T} Integration Completed."],
        ["Delivery address: {A}", "The invoice will be issued to {A}."]),
 "DE": (["!Guten Tag, ich bin {N} und meine Bestellung ist noch nicht da.", "{N} hat dieses Modul letzte Woche neu geschrieben.", "Darüber müssen wir mit {N} reden.", "Das Protokoll wird von {N} verschickt.", "Den Serverzugang hatte {N} beantragt, weißt du noch?", "Ich habe den Vertrag heute früh an {N} weitergeleitet."],
        ["// HINWEIS: {N} optimiert diesen Teil", "# vorübergehend deaktiviert, weil {N} darum bat"], ["feat(api): Export-Endpunkt für {N} hinzugefügt", "revert: auf Wunsch von {N} zurückgesetzt"],
        ["Bei der Installation von {T} gab es einen Abhängigkeitsfehler.", "Wir überlegen, {U} statt {T} zu verwenden.", "Der Aufruf {F} läuft sehr langsam.", "Der Drucker in der Filiale {C} ist wieder defekt.", "Wöchentlicher Statusbericht: Integration von {T} Abgeschlossen."],
        ["Lieferadresse: {A}", "Die Rechnung geht an {A}."]),
 "ES": (["!Buenas, soy {N} y mi pedido todavía no ha llegado.", "{N} reescribió este módulo desde cero la semana pasada.", "Tenemos que hablar de esto con {N}.", "Las notas de la reunión las compartirá {N}.", "Fue {N} quien pidió acceso al servidor, ¿recuerdas?", "Reenvié el contrato a {N} esta mañana."],
        ["// NOTA: {N} optimizará esta parte", "# desactivado temporalmente porque lo pidió {N}"], ["feat(api): endpoint de exportación para {N}", "revert: se revierte a petición de {N}"],
        ["Tuvimos un error de dependencias al instalar {T}.", "Estamos pensando en usar {U} en lugar de {T}.", "La llamada a {F} va muy lenta.", "La impresora de la sucursal de {C} se averió otra vez.", "Informe Semanal de Estado: Integración de {T} Completada."],
        ["Dirección de entrega: {A}", "La factura se emitirá a {A}."]),
 "JA": (["!お世話になります。{N}と申します。注文がまだ届いていません。", "{N}が先週このモジュールを書き直しました。", "この件は{N}と相談する必要があります。", "議事録は{N}が共有します。", "サーバーのアクセス権を申請したのは{N}でしたよね。", "今朝、契約書を{N}に転送しました。"],
        ["// 注: {N}がここを最適化する予定", "# {N}の依頼で一時的に無効化"], ["feat(api): {N}向けエクスポートAPIを追加", "revert: {N}の要望で元に戻す"],
        ["{T}のインストール中に依存関係エラーが出ました。", "{T}の代わりに{U}を使うことを検討しています。", "{F}の呼び出しがとても遅いです。", "{C}支店のプリンターがまた故障しました。", "週次ステータス報告：{T}連携が完了しました。"],
        ["配送先住所：{A}", "請求書は{A}宛てに発行されます。"]),
 "KO": (["!안녕하세요, 저는 {N}입니다. 주문한 상품이 아직 오지 않았어요.", "지난주에 {N}에게 이 모듈 재작성을 맡겼습니다.", "이 건은 {N}와 상의해야 합니다.", "회의록은 {N}에게 받으세요.", "서버 접근 권한은 {N}의 요청이었죠?", "오늘 아침 계약서를 {N}에게 전달했습니다."],
        ["// 참고: {N}에게 최적화 요청함", "# {N}의 요청으로 임시 비활성화"], ["feat(api): {N}의 요청으로 내보내기 엔드포인트 추가", "revert: {N}에게 확인 후 롤백"],
        ["{T} 설치 중에 의존성 오류가 발생했습니다.", "{T} 대신 {U} 사용을 검토하고 있습니다.", "{F} 호출이 매우 느립니다.", "{C} 지점 프린터가 또 고장 났습니다.", "주간 현황 보고: {T} 연동이 완료되었습니다."],
        ["배송 주소: {A}", "청구서는 {A}로 발행됩니다."]),
 "HI": (["!नमस्कार, मैं {N} हूँ और मेरा ऑर्डर अभी तक नहीं आया।", "{N} ने पिछले हफ्ते यह मॉड्यूल दोबारा लिखा।", "इस बारे में हमें {N} से बात करनी होगी।", "बैठक के नोट्स {N} साझा करेंगे।", "सर्वर एक्सेस {N} ने माँगा था, याद है?", "आज सुबह मैंने अनुबंध {N} को भेज दिया।"],
        ["// नोट: {N} इस हिस्से को बेहतर करेंगे", "# {N} के कहने पर अस्थायी रूप से बंद"], ["feat(api): {N} के लिए एक्सपोर्ट एंडपॉइंट जोड़ा", "revert: {N} के अनुरोध पर वापस लिया"],
        ["{T} इंस्टॉल करते समय डिपेंडेंसी एरर आया।", "हम {T} की जगह {U} इस्तेमाल करने की सोच रहे हैं।", "{F} कॉल बहुत धीमी चल रही है।", "{C} शाखा का प्रिंटर फिर खराब हो गया।", "साप्ताहिक स्थिति रिपोर्ट: {T} एकीकरण पूरा हुआ।"],
        ["डिलीवरी का पता: {A}", "बिल {A} के पते पर बनेगा।"],
        ["!Namaskar, main {N} hoon aur mera order abhi tak nahi aaya.", "{N} ne pichhle hafte yeh module dobara likha.", "Is baare mein humein {N} se baat karni hogi.", "Aaj subah maine contract {N} ko bhej diya."]),
},
"dev": {
 "TR": (["!Merhaba, adım {N}, hesabıma giriş yapamıyorum.", "Dün {N} ile toplantı yaptık ve deploy planını konuştuk.", "Bu ticket'ı {N} açmış, öncelik yüksek görünüyor.", "Müşteri temsilcisi {N} konuyu inceleyecek.", "{N} yarın izinli olduğu için review'u ben yapacağım.", "{G} gönderdiği log dosyasını inceler misin?", "Bu PR'ı {D} atar mısın?", "Onay {A} gelmeden merge etmeyelim."],
        ["# TODO: {N} bu fonksiyonu yeniden yazacak", "// {N} tarafından eklendi, dokunmayın"], ["fix(auth): {N} tarafından bildirilen oturum hatası düzeltildi", "docs: {N} için kurulum notları eklendi"],
        ["{T} sürümünü yükselttikten sonra build kırıldı.", "{T} ile {U} arasındaki bağlantı zaman aşımına uğruyor.", "{F} fonksiyonu null dönüyor, kontrol eder misin?", "Yeni veri merkezi {C} bölgesinde açılacak.", "Pazartesi Sabah Toplantısı Notları: {T} Geçişi Ertelendi."],
        ["Kargoyu şu adrese gönderin: {A}", "Yeni ev adresim {A} olarak güncellensin."]),
 "EN": (["!Hi, my name is {N} and I can't log into my account.", "Yesterday I met with {N} to discuss the deploy plan.", "This ticket was opened by {N}, looks high priority.", "Our account manager {N} will look into the issue.", "{N} is out tomorrow so I will do the review.", "Can you draft a reply to {N} about the refund?"],
        ["# TODO: {N} will rewrite this function", "// added by {N}, do not touch"], ["fix(auth): session bug reported by {N}", "docs: add setup notes for {N}"],
        ["After upgrading {T} the build broke.", "The connection between {T} and {U} keeps timing out.", "The {F} function returns null, can you check?", "The new data center will open in the {C} region.", "Monday Standup Notes: The {T} Migration Was Postponed."],
        ["Please ship the order to {A}.", "My new home address is {A}, please update it."]),
 "DE": (["!Hallo, ich heiße {N} und kann mich nicht anmelden.", "Gestern habe ich mit {N} über den Deploy-Plan gesprochen.", "Dieses Ticket wurde von {N} eröffnet und hat hohe Priorität.", "Unsere Kundenbetreuung, {N}, kümmert sich um das Problem.", "{N} ist morgen nicht da, deshalb mache ich das Review.", "Kannst du eine Antwort an {N} wegen der Erstattung schreiben?"],
        ["# TODO: {N} schreibt diese Funktion neu", "// von {N} hinzugefügt, nicht anfassen"], ["fix(auth): von {N} gemeldeter Session-Fehler behoben", "docs: Installationshinweise für {N} ergänzt"],
        ["Nach dem Upgrade von {T} ist der Build kaputt.", "Die Verbindung zwischen {T} und {U} läuft in einen Timeout.", "Die Funktion {F} gibt null zurück, kannst du nachsehen?", "Das neue Rechenzentrum wird in der Region {C} eröffnet.", "Notizen zum Montagsmeeting: Die Migration auf {T} wurde verschoben."],
        ["Bitte senden Sie die Bestellung an {A}.", "Meine neue Adresse lautet {A}, bitte aktualisieren."]),
 "ES": (["!Hola, me llamo {N} y no puedo entrar en mi cuenta.", "Ayer me reuní con {N} para hablar del plan de despliegue.", "Este ticket lo abrió {N} y parece de alta prioridad.", "Nuestra gestora de cuentas {N} revisará el problema.", "{N} no está mañana, así que haré yo la revisión.", "¿Puedes redactar una respuesta para {N} sobre el reembolso?"],
        ["# TODO: {N} reescribirá esta función", "// añadido por {N}, no tocar"], ["fix(auth): corregido el error de sesión reportado por {N}", "docs: notas de instalación para {N}"],
        ["Después de actualizar {T} la compilación falló.", "La conexión entre {T} y {U} agota el tiempo de espera.", "La función {F} devuelve null, ¿puedes revisarla?", "El nuevo centro de datos abrirá en la región de {C}.", "Notas de la Reunión del Lunes: La Migración a {T} Se Pospuso."],
        ["Por favor envíen el pedido a {A}.", "Mi nueva dirección es {A}, actualícenla."]),
 "JA": (["!こんにちは、私は{N}です。アカウントにログインできません。", "昨日{N}とデプロイ計画について打ち合わせをしました。", "このチケットは{N}が起票しました。優先度は高いです。", "担当の{N}がこの問題を確認します。", "{N}は明日休みなので、私がレビューします。", "返金について{N}への返信を下書きしてくれますか。"],
        ["# TODO: {N}がこの関数を書き直す", "// {N}が追加、触らないこと"], ["fix(auth): {N}から報告されたセッション不具合を修正", "docs: {N}向けのセットアップ手順を追加"],
        ["{T}をアップグレードした後、ビルドが壊れました。", "{T}と{U}の間の接続がタイムアウトします。", "{F}関数がnullを返します。確認してもらえますか。", "新しいデータセンターは{C}リージョンに開設されます。", "月曜定例メモ：{T}への移行は延期されました。"],
        ["注文は{A}に送ってください。", "新しい住所は{A}です。更新をお願いします。"]),
 "KO": (["!안녕하세요, 제 이름은 {N}입니다. 계정에 로그인할 수 없습니다.", "어제 {N}에게 배포 계획을 설명했습니다.", "이 티켓은 {N}의 요청으로 등록되었고 우선순위가 높습니다.", "담당자 {N}에게 문의해 주세요.", "{N}도 내일 회의에 참석합니다.", "환불 건으로 {N}한테 보낼 답장을 작성해 줄래요?"],
        ["# TODO: {N}에게 이 함수 재작성 요청", "// {N}의 추가분, 수정 금지"], ["fix(auth): {N}의 제보로 세션 버그 수정", "docs: {N}에게 전달할 설치 문서 추가"],
        ["{T} 업그레이드 후 빌드가 깨졌습니다.", "{T}와 {U} 사이의 연결이 타임아웃됩니다.", "{F} 함수가 null을 반환합니다. 확인해 주시겠어요?", "새 데이터 센터는 {C} 리전에 개설됩니다.", "월요일 정기 회의 메모: {T} 마이그레이션이 연기되었습니다."],
        ["주문은 {A}로 보내 주세요.", "새 주소는 {A}입니다. 변경 부탁드립니다."]),
 "HI": (["!नमस्ते, मेरा नाम {N} है और मैं अपने खाते में लॉगिन नहीं कर पा रहा हूँ।", "कल मैंने {N} के साथ डिप्लॉय योजना पर चर्चा की।", "यह टिकट {N} ने खोला है और प्राथमिकता अधिक है।", "हमारे खाता प्रबंधक {N} इस समस्या को देखेंगे।", "{N} कल छुट्टी पर हैं इसलिए रिव्यू मैं करूँगा।", "क्या आप रिफंड के बारे में {N} को जवाब लिख सकते हैं?"],
        ["# TODO: {N} इस फ़ंक्शन को दोबारा लिखेंगे", "// {N} द्वारा जोड़ा गया, न छुएँ"], ["fix(auth): {N} द्वारा बताई गई सेशन त्रुटि ठीक की", "docs: {N} के लिए सेटअप नोट्स जोड़े"],
        ["{T} को अपग्रेड करने के बाद बिल्ड टूट गया।", "{T} और {U} के बीच कनेक्शन टाइमआउट हो रहा है।", "{F} फ़ंक्शन null लौटा रहा है, क्या आप देख सकते हैं?", "नया डेटा सेंटर {C} क्षेत्र में खुलेगा।", "सोमवार बैठक नोट्स: {T} माइग्रेशन स्थगित कर दिया गया।"],
        ["कृपया ऑर्डर इस पते पर भेजें: {A}", "मेरा नया पता {A} है, कृपया अपडेट करें।"],
        ["!Namaste, mera naam {N} hai aur main apne account mein login nahi kar pa raha hoon.", "Kal maine {N} ke saath deploy plan par charcha ki.", "Yeh ticket {N} ne khola hai aur priority zyada hai.", "Kya aap refund ke baare mein {N} ko jawab likh sakte hain?"]),
},
"test": {
 "TR": (["!İyi günler, ismim {N}, faturamda bir yanlışlık var.", "Staging ortamını {N} kurdu, sorular ona gitsin.", "{N} bu sabah production'a erişemediğini yazdı.", "Yeni stajyerimiz {N} pazartesi başlıyor.", "Sözleşmeyi {N} imzaladıktan sonra anahtarları döndürürüz.", "{G} hesabı neden kilitlendi, bakabilir misin?", "Yedeklerin yerini {D} sordum ama cevap gelmedi.", "Bu hata raporu {A} iletildi."],
        ["/* FIXME: {N} bu sorguyu indeksleyecek */", "-- {N} onaylayana kadar bu tabloyu silmeyin"], ["perf(db): {N} için yavaş rapor sorgusu hızlandırıldı", "chore: {N} ekipten ayrıldığı için CODEOWNERS güncellendi"],
        ["{T} loglarında sürekli uyarı görüyorum.", "Bu servisi {T} üzerinden {U} tarafına taşıyalım mı?", "Testte {F} beklenmedik şekilde exception fırlatıyor.", "{C} tarafındaki kullanıcılar yavaşlıktan şikayetçi.", "Sprint Değerlendirmesi: {T} Lisansı Yenilenecek."],
        ["Lütfen ürünü {A} adresinden teslim alın.", "Kayıtlı ikametgah: {A}"]),
 "EN": (["!Good afternoon, this is {N} and there is a mistake on my invoice.", "The staging environment was set up by {N}, send questions there.", "{N} wrote this morning that production was unreachable.", "Our new intern {N} starts on Monday.", "We rotate the keys once {N} has signed the contract.", "Did anyone hear back from {N} about the backups?"],
        ["/* FIXME: {N} is going to index this query */", "-- do not drop this table until {N} approves"], ["perf(db): speed up slow report query for {N}", "chore: update CODEOWNERS since {N} left the team"],
        ["I keep seeing warnings in the {T} logs.", "Should we move this service from {T} over to {U}?", "In the test, {F} throws an unexpected exception.", "Users on the {C} side are complaining about slowness.", "Sprint Review: The {T} License Will Be Renewed."],
        ["Kindly collect the item from {A}.", "Registered residence: {A}"]),
 "DE": (["!Guten Abend, mein Name ist {N} und auf meiner Rechnung ist ein Fehler.", "Die Staging-Umgebung hat {N} aufgesetzt, Fragen bitte dorthin.", "{N} schrieb heute Morgen, dass Production nicht erreichbar war.", "Unser neuer Praktikant {N} fängt am Montag an.", "Wir rotieren die Schlüssel, sobald {N} den Vertrag unterschrieben hat.", "Hat jemand von {N} etwas zu den Backups gehört?"],
        ["/* FIXME: {N} wird diese Abfrage indizieren */", "-- Tabelle nicht löschen, bis {N} zustimmt"], ["perf(db): langsame Berichtsabfrage für {N} beschleunigt", "chore: CODEOWNERS angepasst, da {N} das Team verlassen hat"],
        ["Ich sehe ständig Warnungen in den Logs von {T}.", "Sollen wir diesen Dienst von {T} zu {U} umziehen?", "Im Test wirft {F} eine unerwartete Exception.", "Die Nutzer am Standort {C} beschweren sich über Langsamkeit.", "Sprint-Rückblick: Die Lizenz für {T} Wird Verlängert."],
        ["Bitte holen Sie die Ware bei {A} ab.", "Gemeldeter Wohnsitz: {A}"]),
 "ES": (["!Buenas tardes, mi nombre es {N} y hay un error en mi factura.", "El entorno de staging lo montó {N}, las dudas van ahí.", "{N} escribió esta mañana que producción no respondía.", "Nuestro nuevo becario {N} empieza el lunes.", "Rotamos las claves cuando {N} haya firmado el contrato.", "¿Alguien sabe algo de {N} sobre las copias de seguridad?"],
        ["/* FIXME: {N} va a indexar esta consulta */", "-- no borrar esta tabla hasta que {N} lo apruebe"], ["perf(db): consulta lenta de informes acelerada para {N}", "chore: se actualiza CODEOWNERS porque {N} dejó el equipo"],
        ["Veo avisos constantes en los registros de {T}.", "¿Movemos este servicio de {T} a {U}?", "En la prueba, {F} lanza una excepción inesperada.", "Los usuarios de la zona de {C} se quejan de lentitud.", "Revisión del Sprint: Se Renovará la Licencia de {T}."],
        ["Recoja el artículo en {A}, por favor.", "Domicilio registrado: {A}"]),
 "JA": (["!お疲れ様です。{N}と言います。請求書に誤りがあります。", "ステージング環境は{N}が構築したので、質問はそちらへ。", "{N}から今朝、本番に接続できないと連絡がありました。", "新しいインターンの{N}は月曜日から来ます。", "{N}が契約書に署名したら鍵をローテーションします。", "バックアップの件、{N}から返事はありましたか。"],
        ["/* FIXME: {N}がこのクエリにインデックスを張る */", "-- {N}の承認までこのテーブルを削除しないこと"], ["perf(db): {N}向けに遅いレポートクエリを高速化", "chore: {N}の異動に伴いCODEOWNERSを更新"],
        ["{T}のログに警告が出続けています。", "このサービスを{T}から{U}へ移しましょうか。", "テストで{F}が予期しない例外を投げます。", "{C}側のユーザーから遅いという苦情が来ています。", "スプリント振り返り：{T}のライセンスを更新します。"],
        ["商品は{A}でお受け取りください。", "登録住所：{A}"]),
 "KO": (["!수고 많으십니다. 저는 {N}이라고 합니다. 청구서에 오류가 있습니다.", "스테이징 환경은 {N}에게 문의하세요.", "오늘 아침 {N}한테서 운영 서버 접속 불가 메시지가 왔습니다.", "새 인턴 {N}의 첫 출근은 월요일입니다.", "계약서 서명은 {N}에게 받은 뒤 키를 교체합니다.", "백업 건으로 {N}에게 답장 받은 사람 있나요?"],
        ["/* FIXME: {N}에게 쿼리 인덱싱 맡김 */", "-- {N}의 승인 전까지 테이블 삭제 금지"], ["perf(db): {N}의 요청으로 느린 리포트 쿼리 개선", "chore: {N}의 퇴사로 CODEOWNERS 갱신"],
        ["{T} 로그에 경고가 계속 보입니다.", "이 서비스를 {T}에서 {U}로 옮길까요?", "테스트에서 {F}가 예상치 못한 예외를 던집니다.", "{C} 쪽 사용자들이 느리다고 불만입니다.", "스프린트 회고: {T} 라이선스를 갱신합니다."],
        ["상품은 {A}에서 수령해 주세요.", "등록 거주지: {A}"]),
 "HI": (["!शुभ संध्या, मेरा नाम {N} है और मेरे बिल में गलती है।", "स्टेजिंग एनवायरनमेंट {N} ने बनाया था, सवाल उनसे पूछें।", "{N} ने आज सुबह लिखा कि प्रोडक्शन नहीं खुल रहा।", "हमारे नए इंटर्न {N} सोमवार से आएँगे।", "{N} के हस्ताक्षर के बाद हम चाबियाँ बदल देंगे।", "बैकअप के बारे में क्या {N} का कोई जवाब आया?"],
        ["/* FIXME: {N} इस क्वेरी पर इंडेक्स लगाएँगे */", "-- {N} की मंज़ूरी तक यह टेबल न हटाएँ"], ["perf(db): {N} के लिए धीमी रिपोर्ट क्वेरी तेज़ की", "chore: {N} के टीम छोड़ने पर CODEOWNERS बदला"],
        ["{T} के लॉग में लगातार चेतावनी दिख रही है।", "क्या इस सर्विस को {T} से {U} पर ले जाएँ?", "टेस्ट में {F} अप्रत्याशित एक्सेप्शन फेंक रहा है।", "{C} की तरफ़ के यूज़र धीमेपन की शिकायत कर रहे हैं।", "स्प्रिंट समीक्षा: {T} का लाइसेंस नवीनीकृत होगा।"],
        ["कृपया सामान {A} से ले लें।", "पंजीकृत निवास: {A}"],
        ["!Shubh sandhya, mera naam {N} hai aur mere bill mein galti hai.", "Staging environment {N} ne banaya tha, sawaal unse poochhein.", "{N} ne aaj subah likha ki production nahi khul raha.", "Backup ke baare mein kya {N} ka koi jawab aaya?"]),
},
"test2": {
 "TR": (["!Kolay gelsin, ben {N}, aboneliğimi iptal etmek istiyorum.", "Nöbet listesinde bu hafta {N} var.", "{N} dün gece alarmı susturmuş ama kayıt düşmemiş.", "Demo sunumunu {N} yapacak, slaytlar hazır.", "Tedarikçi tarafında muhatabımız {N}, telefonu bende var.", "{G} laptopunda sertifika süresi dolmuş.", "VPN hesabını {D} açtık mı?", "Geri bildirim {A} geldi, özetini çıkardım."],
        ["<!-- {N} bu bölümü çevirecek -->", "; {N} taşınana kadar eski yol kalsın"], ["test: {N} için e2e senaryosu yazıldı", "ci: {N} önerisiyle cache anahtarı değiştirildi"],
        ["{T} dokümantasyonu bu konuda çok eksik.", "{T} çökünce {U} de peşinden gidiyor.", "Profilde en çok zamanı {F} harcıyor.", "{C} veri merkezinde planlı bakım var.", "Mimari Kurul Kararı: {T} Kullanımı Onaylandı."],
        ["İade paketini {A} adresine yollayacağım.", "Şirket merkezi: {A}"]),
 "EN": (["!Hey there, {N} here, I would like to cancel my subscription.", "This week's on-call is {N}.", "{N} silenced the alert last night but logged nothing.", "The demo will be presented by {N}, slides are ready.", "Our contact at the vendor is {N}, I have the number.", "Has the VPN account for {N} been created yet?"],
        ["<!-- {N} will translate this section -->", "; keep the old path until {N} has migrated"], ["test: add e2e scenario for {N}", "ci: change cache key as suggested by {N}"],
        ["The {T} documentation is really lacking on this.", "When {T} crashes, {U} goes down right after.", "Most of the time in the profile is spent in {F}.", "There is planned maintenance at the {C} data center.", "Architecture Board Decision: Use of {T} Approved."],
        ["I will send the return parcel to {A}.", "Company headquarters: {A}"]),
 "DE": (["!Grüß Gott, hier ist {N}, ich möchte mein Abo kündigen.", "Bereitschaft hat diese Woche {N}.", "{N} hat den Alarm gestern Nacht stummgeschaltet, aber nichts notiert.", "Die Demo hält {N}, die Folien sind fertig.", "Unser Ansprechpartner beim Lieferanten ist {N}, ich habe die Nummer.", "Wurde das VPN-Konto für {N} schon angelegt?"],
        ["<!-- {N} übersetzt diesen Abschnitt -->", "; alten Pfad behalten, bis {N} migriert hat"], ["test: E2E-Szenario für {N} ergänzt", "ci: Cache-Key nach Vorschlag von {N} geändert"],
        ["Die Dokumentation von {T} ist dazu sehr dünn.", "Wenn {T} abstürzt, fällt {U} gleich mit aus.", "Die meiste Zeit im Profil verbringt {F}.", "Im Rechenzentrum {C} gibt es eine geplante Wartung.", "Beschluss des Architekturgremiums: Einsatz von {T} Genehmigt."],
        ["Ich schicke das Rücksendepaket an {A}.", "Firmensitz: {A}"]),
 "ES": (["!Qué tal, aquí {N}, quiero cancelar mi suscripción.", "La guardia de esta semana es de {N}.", "{N} silenció la alerta anoche pero no dejó registro.", "La demo la presentará {N}, las diapositivas están listas.", "Nuestro contacto en el proveedor es {N}, tengo el número.", "¿Ya se creó la cuenta de VPN para {N}?"],
        ["<!-- {N} traducirá esta sección -->", "; mantener la ruta antigua hasta que {N} migre"], ["test: escenario e2e añadido para {N}", "ci: clave de caché cambiada por sugerencia de {N}"],
        ["La documentación de {T} es muy escasa en este punto.", "Cuando {T} se cae, {U} se cae justo después.", "La mayor parte del tiempo del perfil se va en {F}.", "Hay mantenimiento programado en el centro de datos de {C}.", "Decisión del Comité de Arquitectura: Uso de {T} Aprobado."],
        ["Enviaré el paquete de devolución a {A}.", "Sede de la empresa: {A}"]),
 "JA": (["!はじめまして、{N}です。サブスクリプションを解約したいです。", "今週のオンコールは{N}です。", "{N}が昨夜アラートを止めましたが、記録がありません。", "デモは{N}が発表します。スライドは準備済みです。", "ベンダー側の窓口は{N}で、電話番号は控えています。", "{N}のVPNアカウントはもう作成しましたか。"],
        ["<!-- {N}がこの節を翻訳する -->", "; {N}の移行が終わるまで旧パスを残す"], ["test: {N}向けのe2eシナリオを追加", "ci: {N}の提案でキャッシュキーを変更"],
        ["{T}のドキュメントはこの点が不足しています。", "{T}が落ちると{U}も続けて落ちます。", "プロファイルでは{F}に最も時間がかかっています。", "{C}データセンターで計画メンテナンスがあります。", "アーキテクチャ委員会の決定：{T}の利用を承認。"],
        ["返品の荷物は{A}に送ります。", "本社所在地：{A}"]),
 "KO": (["!처음 뵙겠습니다. {N}입니다. 구독을 해지하고 싶습니다.", "이번 주 온콜은 {N}에게 넘겼습니다.", "어젯밤 알람은 {N}의 계정으로 꺼졌는데 기록이 없습니다.", "데모 발표는 {N}에게 부탁했고 슬라이드는 준비됐습니다.", "공급사 담당자 {N}의 연락처는 제가 가지고 있습니다.", "{N}의 VPN 계정은 생성했나요?"],
        ["<!-- {N}에게 이 섹션 번역 요청 -->", "; {N}의 이전 완료 전까지 기존 경로 유지"], ["test: {N}의 사례로 e2e 시나리오 추가", "ci: {N}의 제안으로 캐시 키 변경"],
        ["{T} 문서는 이 부분이 많이 부족합니다.", "{T}가 죽으면 {U}도 바로 따라 죽습니다.", "프로파일에서 시간을 가장 많이 쓰는 것은 {F}입니다.", "{C} 데이터 센터에 계획된 점검이 있습니다.", "아키텍처 위원회 결정: {T} 사용 승인."],
        ["반품 상자는 {A}로 보내겠습니다.", "본사 소재지: {A}"]),
 "HI": (["!प्रणाम, मैं {N} बोल रहा हूँ, मुझे अपनी सदस्यता रद्द करनी है।", "इस हफ्ते ऑन-कॉल {N} हैं।", "{N} ने कल रात अलर्ट बंद किया पर कुछ दर्ज नहीं किया।", "डेमो {N} प्रस्तुत करेंगे, स्लाइड तैयार हैं।", "वेंडर की ओर से हमारे संपर्क {N} हैं, नंबर मेरे पास है।", "क्या {N} का वीपीएन खाता बन गया?"],
        ["<!-- {N} इस खंड का अनुवाद करेंगे -->", "; {N} के माइग्रेट होने तक पुराना पाथ रखें"], ["test: {N} के लिए e2e परिदृश्य जोड़ा", "ci: {N} के सुझाव पर कैश की बदली"],
        ["{T} के दस्तावेज़ में इस बारे में बहुत कम लिखा है।", "{T} के क्रैश होते ही {U} भी गिर जाता है।", "प्रोफ़ाइल में सबसे ज़्यादा समय {F} ले रहा है।", "{C} डेटा सेंटर में नियोजित रखरखाव है।", "आर्किटेक्चर बोर्ड का निर्णय: {T} के उपयोग को मंज़ूरी।"],
        ["वापसी का पार्सल मैं {A} पर भेजूँगा।", "कंपनी मुख्यालय: {A}"],
        ["!Pranam, main {N} bol raha hoon, mujhe apni subscription cancel karni hai.", "Is hafte on-call {N} hain.", "{N} ne kal raat alert band kiya par kuch darj nahi kiya.", "Kya {N} ka VPN account ban gaya?"]),
},
}
STRUCT = {
 "train": dict(json=['{{"ts":"2026-01-07T11:02:13Z","level":"info","event":"login","user_full_name":"{N}","uid":{n}}}', '{{"type":"audit","actor":"{N}","action":"export","rows":{n}}}'],
               email=["To: {N} <u{n}@example.org>\nSubject: invoice {n}", 'Cc: "{N}" <team{n}@example.net>'],
               csv=["{n};{N};gold;2025-11-02;paid", "id,name,plan\n{n},{N},basic"],
               trace=['Traceback (most recent call last):\n  File "/srv/app/billing.py", line {n}, in charge\n    raise LookupError("no card on file for {N}")', "panic: user {N} has no tenant\n\ngoroutine {n} [running]:\nmain.resolve(0xc000{n})\n\t/src/app/resolve.go:{n} +0x1d"]),
 "dev": dict(json=['{{"level":"info","ts":"2026-03-14T09:12:44Z","msg":"profile updated","customer_name":"{N}","id":{n}}}', '{{"severity":"notice","request":{n},"owner":"{N}","status":"queued"}}'],
             email=["From: {N} <user{n}@example.com>\nSubject: Re: #{n}", "Reply-To: {N} <support+{n}@example.com>\nDate: Mon, 2 Mar 2026 10:14:09 +0300"],
             csv=["{n},{N},premium,2026-03-14,active", "{N}\t{n}\tpending\t2026-02-01"],
             trace=["java.lang.IllegalStateException: no invoice for customer {N}\n\tat com.acme.billing.InvoiceService.load(InvoiceService.java:{n})", "Error: profile for {N} is locked\n    at saveProfile (/app/src/profile.js:{n}:13)\n    at async handler (/app/src/routes.js:88:5)"]),
 "test": dict(json=['{{"@timestamp":"2026-05-21T16:40:02Z","log.level":"warn","message":"password reset requested","account_holder":"{N}","ticket":{n}}}', '{{"evt":"signup","data":{{"fullName":"{N}","ref":{n}}},"ok":true}}'],
              email=["Sender: {N} <no-reply{n}@example.io>\nSubject: Fwd: contract {n}", "Bcc: {N} <ops{n}@example.org>\nX-Ticket: {n}"],
              csv=['"{n}","{N}","enterprise","2026-05-21"', "{N}|{n}|trial|expired"],
              trace=["System.InvalidOperationException: Subscription for {N} already cancelled\n   at Billing.Cancel(Int32 id) in C:\\src\\Billing.cs:line {n}", "thread 'main' panicked at src/users.rs:{n}:9:\nno such member: {N}\nnote: run with `RUST_BACKTRACE=1` environment variable to display a backtrace"]),
 "test2": dict(json=['{{"time":"2026-08-09T07:15:31Z","lvl":"error","text":"payment declined","cardholder":"{N}","order":{n}}}', '{{"kind":"invite","payload":{{"invitee":"{N}","seat":{n}}}}}'],
               email=["Delivered-To: {N} <inbox{n}@example.net>\nSubject: AW: Angebot {n}", 'From: "{N}" <billing{n}@example.com>\nMessage-ID: <{n}@mail.example.com>'],
               csv=['{n},"{N}",free,2026-08-09,churned', "name;seat\n{N};{n}"],
               trace=["ActiveRecord::RecordNotFound (Couldn't find Member with name={N}):\n  app/controllers/members_controller.rb:{n}:in `show'", "Fatal error: Uncaught RuntimeException: Order owner {N} missing in /var/www/app/Order.php:{n}\nStack trace:\n#0 {{main}}"]),
}
NEG_WRAP = {
 "train": ["{S}", "{S}", "/* {S} */", "-- {S}", "build: {S}", '{{"ts":{n},"note":"{S}"}}', "{S};{n};todo"],
 "dev": ["{S}", "{S}", "# {S}", "// {S}", "chore(ci): {S}", '{{"level":"warn","id":{n},"msg":"{S}"}}', "{n},{S},open"],
 "test": ["{S}", "{S}", "<!-- {S} -->", "* {S}", "refactor(core): {S}", '{{"log.level":"info","ticket":{n},"message":"{S}"}}', '"{n}","{S}","closed"'],
 "test2": ["{S}", "{S}", "; {S}", "> {S}", "perf(db): {S}", '{{"lvl":"debug","order":{n},"text":"{S}"}}', "{S}|{n}|wontfix"],
}
ADDR_STRUCT = {
 "train": ['{{"kind":"shipment","id":{n},"dest":"{A}"}}', "{n};{A};standard"],
 "dev": ['{{"event":"order_created","order_id":{n},"shipping_address":"{A}"}}', '{n},"{A}",express,2026-03-14', "Delivery-Address: {A}\nOrder: #{n}"],
 "test": ['{{"evt":"address_change","ref":{n},"billing":{{"street_address":"{A}"}}}}', '"{n}","{A}","pickup"', "X-Ship-To: {A}\nX-Ticket: {n}"],
 "test2": ['{{"lvl":"info","order":{n},"deliver_to":"{A}"}}', "{A}|{n}|courier", "Return-Address: {A}\nRMA: {n}"],
}
# Tech / product / library terms: explicit disjoint lists. dev = spike-1 list. train terms come from the public stoplist minus all of these.
TECH = {
 "dev": G1.TECH,
 "test": W("Ansible Cassandra Consul Vault Nomad Helm Istio Envoy Traefik Caddy Hadoop Spark Flink Airflow Jupyter Pandas PyTorch Keras Gradle Maven Bazel Babel Jest Mocha Cypress Selenium Puppeteer Express Fastify Nuxt Remix Astro Deno Zig Elixir Erlang Haskell Scala Julia Perl Lua Dart Flutter Electron Tauri Supabase Firebase Vercel Netlify Heroku Sentry Datadog Kibana Logstash Splunk RabbitMQ Memcached MariaDB SQLite Snowflake Redshift BigQuery Hugo Jekyll Gatsby Travis Jira Figma Otto Lambda"),
 "test2": W("Pulumi Packer Vagrant Podman Buildah Skaffold Argo Flux Tekton Harbor Rancher Linkerd Cilium Calico Falco Trivy Clair Jaeger Zipkin Loki Tempo Mimir Thanos Cortex Vitess CockroachDB TiDB ScyllaDB Neo4j ArangoDB InfluxDB ClickHouse Druid Pinot Presto Trino Hive Storm Samza Beam NiFi Kong Tyk Apigee Okta Keycloak Zookeeper Etcd Solr Lucene Sphinx Poetry Conda Homebrew Chocolatey Gitea Bitbucket Bamboo TeamCity Nagios Zabbix Icinga Varnish HAProxy Squid Postfix"),
 "train": W("Symfony Rails Ember Backbone Gulp Grunt Rollup Parcel Yarn Composer Pip Cargo Tomcat Jetty Netty Akka Quarkus Micronaut Ktor Gin Echo Fiber Actix Rocket Axum Tokio Hyper Serde Clap Numpy Scipy Matplotlib Seaborn Plotly Streamlit Gunicorn Uvicorn Hibernate Liquibase Flyway Alembic Prisma Sequelize Mongoose Knex Drizzle Storybook Chromatic Lerna Turborepo Nx Docusaurus Sanity Strapi Contentful Algolia Twilio Stripe Plaid Segment Mixpanel Amplitude Looker Tableau Metabase Superset Dagster Prefect Luigi Kubeflow MLflow Ray Dask Polars DuckDB"),
}
FUNCS_ALL = G1.FUNCS + W("getOrderTotal parse_headers handleLogout NewServer validateSchema fetchInvoices render_page buildCache onConnect retryRequest load_plugins createToken updateProfile delete_session sendWebhook compute_hash openSocket flushBuffer read_manifest writeAuditLog scheduleJob cancel_timer encodePayload decode_frame mapToDto filter_rows mergeConfigs split_chunks resolvePath watch_files initTracer close_pool acquireLock release_lease emitMetric collect_stats")
CITY_ALL = {"TR": G1.CITY["TR"] + W("Adana Konya Gaziantep Kayseri Eskişehir Samsun Mersin Diyarbakır Erzurum Denizli"), "EN": G1.CITY["EN"] + W("Manchester Leeds Glasgow Denver Atlanta Houston Sydney Melbourne Auckland Vancouver"),
            "DE": G1.CITY["DE"] + W("Stuttgart Düsseldorf Leipzig Nürnberg Bremen Hannover Wien Zürich Graz Bonn"), "ES": G1.CITY["ES"] + W("Zaragoza Murcia Granada Córdoba Valladolid Vigo Bogotá Lima Santiago Quito"),
            "JA": G1.CITY["JA"] + W("横浜 神戸 仙台 広島 千葉 新潟 熊本 岡山 静岡 金沢"), "KO": G1.CITY["KO"] + W("울산 수원 창원 성남 청주 전주 포항 제주 춘천 천안"), "HI": G1.CITY["HI"] + W("कोलकाता चेन्नई हैदराबाद अहमदाबाद सूरत कानपुर नागपुर इंदौर पटना वाराणसी")}

HON = {"EN": (["Mr. ", "Ms. ", "Dr. ", "Mrs. "], [""]), "DE": (["Herr ", "Frau ", "Dr. "], [""]), "ES": (["Sr. ", "Sra. ", "Don ", "Doña "], [""])}

def name_form(R, loc, g, f, plain, lat=False):
    """-> (prefix, core, suffix, tag); gold span = core."""
    full = f + g if loc in ("JA", "KO") else g + " " + f
    k = R.random()
    if plain or k < 0.45: return "", full, "", ""
    if k < 0.65: return "", (f if loc == "JA" else g), "", "+single"
    if loc == "TR": return "", g, R.choice([" Bey", " Hanım"]), "+hon"
    if loc in HON: return R.choice(HON[loc][0]), f, "", "+hon"
    if loc == "JA": return "", R.choice([f, full]), R.choice(["さん", "様", "さん", "くん"]), "+hon"
    if loc == "KO": return "", full, R.choice(["님", " 님", "씨", " 씨"]), "+hon"
    if lat: return R.choice([("Shri ", full, "", "+hon"), ("", g, " ji", "+hon"), ("Mr. ", f, "", "+hon")])
    return R.choice([("श्री ", full, "", "+hon"), ("श्रीमती ", full, "", "+hon"), ("", f, " जी", "+hon")])

def fill(tpl, marker, pre, core, suf, **kw):
    head, tail = tpl.split(marker, 1)
    if kw: head, tail = head.format(**kw), tail.format(**kw)
    start = len(head) + len(pre)
    return head + pre + core + suf + tail, [start, start + len(core)]

def persons(R, loc, split, n_out, name_pool=None):
    prose, comment, commit = T[split][loc][:3]; lat_prose = T[split][loc][5] if loc == "HI" else None
    out = []
    while len(out) < n_out:
        lat = loc == "HI" and R.random() < 0.3
        gs, fs = name_pool(loc, lat) if name_pool else names("HI_LAT" if lat else loc, split)
        g, f = R.choice(gs), R.choice(fs)
        c = R.choices(["prose", "comment", "commit", "json", "email", "csv", "trace"], [34, 11, 11, 11, 11, 11, 11])[0]
        n = R.randint(1000, 9999)
        if c in STRUCT[split]:
            pre, core, suf, tag = name_form(R, loc, g, f, True, lat)
            text, span = fill(R.choice(STRUCT[split][c]), "{N}", pre, core, suf, n=n)
        else:
            tpl = R.choice(lat_prose if lat and c == "prose" else {"prose": prose, "comment": comment, "commit": commit}[c])
            plain = tpl.startswith("!"); tpl = tpl.lstrip("!")
            m = re.search(r"\{([NGDA])\}", tpl).group(1)
            if m == "N": pre, core, suf, tag = name_form(R, loc, g, f, plain, lat)
            else:  # Turkish case-suffixed forms: Ahmet'in, Ayşe'ye, Mehmet Bey'den
                core = R.choice([g, g + " " + f]); hon = R.choice(["", "", " Bey", " Hanım"]) if core == g else ""
                pre, suf, tag = "", hon + G1.tr_suffix((core + hon).split()[-1], m), "+suffix"
            text, span = fill(tpl, "{" + m + "}", pre, core, suf)
            c += tag
        if lat: c += "+romanised"
        assert text[span[0]:span[1]] == core
        out.append(dict(loc=loc, kind="person", carrier=c, text=text, spans=[span + ["PERSON"]]))
    return out

ADDR = {  # component pools, partitioned per split
 "TR": (W("Atatürk Cumhuriyet Fatih Yenişehir Bahçelievler Çamlık Karşıyaka Gültepe Esentepe Yıldıztepe Hürriyet İstiklal Mimarsinan Barbaros Kazımkarabekir Zafer"), W("Gül Lale Menekşe Çınar Akasya Zambak Papatya Ihlamur Kardelen Nergis Orkide Sümbül Begonya Manolya Leylak Yasemin"),
        ["34710 Kadıköy/İstanbul", "06690 Çankaya/Ankara", "35040 Bornova/İzmir", "16110 Nilüfer/Bursa", "07160 Muratpaşa/Antalya", "01120 Seyhan/Adana", "42060 Selçuklu/Konya", "27090 Şehitkamil/Gaziantep", "38030 Melikgazi/Kayseri", "26130 Tepebaşı/Eskişehir", "55200 Atakum/Samsun", "33110 Yenişehir/Mersin"]),
 "EN": (W("Maple Oak Cedar Elm Washington Lincoln Sunset Highland Birch Willow Jefferson Madison Lakeview Hillcrest Chestnut Franklin"), W("Street Avenue Road Lane Drive Court Boulevard Way"),
        ["Springfield, IL 62704", "Portland, OR 97205", "Austin, TX 78701", "Madison, WI 53703", "Raleigh, NC 27601", "Denver, CO 80202", "Columbus, OH 43215", "Tucson, AZ 85701", "Boise, ID 83702", "Albany, NY 12207", "Tampa, FL 33602", "Omaha, NE 68102"]),
 "DE": (["Hauptstraße", "Bahnhofstraße", "Gartenweg", "Schillerstraße", "Lindenallee", "Am Mühlbach", "Goethestraße", "Kirchgasse", "Dorfstraße", "Bergweg", "Mozartstraße", "Am Sportplatz", "Rosenweg", "Wiesengrund", "Beethovenstraße", "Ringstraße"], [""],
        ["80331 München", "10115 Berlin", "20095 Hamburg", "50667 Köln", "70173 Stuttgart", "04109 Leipzig", "60311 Frankfurt am Main", "90402 Nürnberg", "28195 Bremen", "30159 Hannover", "01067 Dresden", "44135 Dortmund"]),
 "ES": (["Mayor", "de Alcalá", "del Carmen", "San Juan", "de la Paz", "Real", "Nueva", "del Sol", "de Cervantes", "San Miguel", "de la Constitución", "del Prado", "Ancha", "de la Luna", "Santa Ana", "del Río"], ["Calle", "Avenida", "Paseo", "Plaza"],
        ["28013 Madrid", "08002 Barcelona", "41001 Sevilla", "46001 Valencia", "48001 Bilbao", "50001 Zaragoza", "29001 Málaga", "30001 Murcia", "18001 Granada", "47001 Valladolid", "36201 Vigo", "33001 Oviedo"]),
 "JA": (["東京都渋谷区神南", "大阪府大阪市北区梅田", "神奈川県横浜市西区みなとみらい", "愛知県名古屋市中区栄", "福岡県福岡市博多区博多駅前", "北海道札幌市中央区大通西", "京都府京都市中京区烏丸通", "兵庫県神戸市中央区三宮町", "宮城県仙台市青葉区一番町", "広島県広島市中区紙屋町", "千葉県千葉市中央区富士見", "埼玉県さいたま市大宮区桜木町", "新潟県新潟市中央区万代", "静岡県静岡市葵区呉服町", "熊本県熊本市中央区下通", "岡山県岡山市北区表町"], [""], [""]),
 "KO": (["서울특별시 강남구 테헤란로", "서울특별시 마포구 월드컵북로", "부산광역시 해운대구 센텀중앙로", "대구광역시 수성구 동대구로", "인천광역시 연수구 송도과학로", "경기도 성남시 분당구 판교역로", "서울특별시 종로구 세종대로", "서울특별시 송파구 올림픽로", "대전광역시 유성구 대학로", "광주광역시 서구 상무중앙로", "울산광역시 남구 삼산로", "경기도 수원시 영통구 광교로", "경기도 고양시 일산동구 중앙로", "제주특별자치도 제주시 연북로", "강원특별자치도 춘천시 중앙로", "충청북도 청주시 상당구 상당로"], [""], [""]),
 "HI": (["गांधी नगर", "नेहरू कॉलोनी", "शास्त्री नगर", "इंदिरा नगर", "सुभाष मार्ग", "तिलक रोड", "पटेल चौक", "राजेंद्र नगर", "विकास पुरी", "अशोक विहार", "मालवीय नगर", "लाजपत नगर", "सिविल लाइंस", "स्टेशन रोड", "आदर्श कॉलोनी", "शिवाजी पार्क"], [""],
        ["जयपुर, राजस्थान 302015", "लखनऊ, उत्तर प्रदेश 226010", "भोपाल, मध्य प्रदेश 462011", "पटना, बिहार 800001", "इंदौर, मध्य प्रदेश 452001", "नागपुर, महाराष्ट्र 440010", "कानपुर, उत्तर प्रदेश 208001", "रांची, झारखंड 834001", "देहरादून, उत्तराखंड 248001", "रायपुर, छत्तीसगढ़ 492001", "वाराणसी, उत्तर प्रदेश 221001", "जोधपुर, राजस्थान 342001"]),
}
def address(R, loc, split):
    a, b, c = (R.choice(part(x, split, loc + str(i)) or x) for i, x in enumerate(ADDR[loc])); r = R.randint
    if loc == "TR": return f"{a} Mahallesi, {b} Sokak No: {r(1,120)} Daire {r(1,24)}, {c}"
    if loc == "EN": return f"{r(10,9999)} {a} {b}, Apt {r(1,40)}{R.choice('ABCD')}, {c}"
    if loc == "DE": return f"{a} {r(1,180)}, {c}"
    if loc == "ES": return f"{b} {a} {r(1,140)}, {r(1,9)}º {R.choice('ABCD')}, {c}"
    if loc == "JA": return f"〒{r(100,999)}-{r(0,9999):04d} {a}{r(1,5)}丁目{r(1,30)}-{r(1,20)}"
    if loc == "KO": return f"{a} {r(1,400)}, {r(101,120)}동 {r(101,2504)}호"
    return f"मकान नंबर {r(1,300)}, {a}, सेक्टर {r(1,60)}, {c}"

def addresses(R, loc, split, n_out):
    out = []
    for _ in range(n_out):
        tpl = R.choice(T[split][loc][4] * 3 + ADDR_STRUCT[split])
        text, span = fill(tpl, "{A}", "", address(R, loc, split), "", n=R.randint(1000, 9999))
        out.append(dict(loc=loc, kind="address", carrier="addr", text=text, spans=[span + ["ADDRESS"]]))
    return out

def negatives(R, loc, split, n_out, tech=None):
    tech = tech or TECH[split]; funcs = part(FUNCS_ALL, split, "fn"); city = part(CITY_ALL[loc], split, "city" + loc)
    amb_all = G1.AMBIG[loc]; amb = {"dev": amb_all[0:4], "test": amb_all[4:8], "test2": amb_all[8:12], "train": []}[split]
    seen = {}
    while len(seen) < n_out:
        is_amb = bool(amb) and R.random() < 0.15
        s = R.choice(amb) if is_amb else R.choice(T[split][loc][3]).format(T=R.choice(tech), U=R.choice(tech), F=R.choice(funcs), C=R.choice(city))
        text = R.choice(NEG_WRAP[split]).format(S=s, n=R.randint(1000, 9999))
        seen[text] = dict(loc=loc, kind="neg", carrier="ambig" if is_amb else "tech", text=text, spans=[])
    return list(seen.values())

PKG = {"dev": W("lodash react-dom serde tokio left-pad chalk axios numpy hyper regex"), "test": W("express webpack-cli anyhow clap moment debug requests pandas reqwest rand"),
       "test2": W("commander typescript thiserror syn uuid yargs urllib3 boto3 futures bytes"), "train": W("eslint prettier log itoa minimist glob six certifi libc cfg-if rimraf semver idna pyyaml")}
def code_negs(R, split, n_out):  # generator shapes are shared across splits; package names and random payloads differ
    b64 = lambda k: base64.b64encode(R.randbytes(k)).decode(); hexs = lambda k: R.randbytes(k).hex()
    pk = lambda: R.choice(PKG[split]); ri = R.randint; ver = lambda: f"{ri(0,9)}.{ri(0,30)}.{ri(0,9)}"
    ident = lambda: R.choice(part(FUNCS_ALL, split, "fn"))
    gens = [
        lambda: f'"resolved": "https://registry.npmjs.org/{pk()}/-/{pk()}-{ver()}.tgz", "integrity": "sha512-{b64(64)}"',
        lambda: f'name = "{pk()}"\nversion = "{ver()}"\nchecksum = "{hexs(32)}"',
        lambda: f"request_id={uuid.UUID(int=R.getrandbits(128))} trace={uuid.UUID(int=R.getrandbits(128))} span={hexs(8)}",
        lambda: "!function(e,t){var n=e." + hexs(2) + ",r=t(" + str(ri(1, 99)) + ");n&&r.d(t,{a:function(){return o}});for(var i=0;i<n.length;i++)r[i]=n[i]^" + str(ri(1, 255)) + "}(window,__webpack_require__);",
        lambda: f"{pk()}=={ver()} --hash=sha256:{hexs(32)}",
        lambda: f"github.com/{pk()}/{pk()} v{ver()} h1:{b64(32)}",
        lambda: f'{pk()}@^{ver()}:\n  version "{ver()}"\n  resolved "https://registry.yarnpkg.com/{pk()}/-/{pk()}-{ver()}.tgz#{hexs(20)}"',
        lambda: f"{hexs(4)}  " + " ".join(hexs(2) for _ in range(8)) + "  |" + b64(9) + "|",
        lambda: f"eyJhbGciOiJIUzI1NiJ9.{b64(48).rstrip('=')}.{b64(32).rstrip('=')}",
        lambda: f"const {ident()}Result = await {ident()}({ident()}(ctx, opts), {{ retries: {ri(1,9)}, timeoutMs: {ri(100,9000)} }});",
        lambda: f".a{hexs(2)}{{margin:0;padding:{ri(0,9)}px}}.b{hexs(2)}>.c{hexs(1)}{{display:flex;gap:{ri(1,9)}px}}@media(max-width:{ri(300,900)}px){{.a{hexs(2)}{{display:none}}}}",
        lambda: f"{hexs(20)} {hexs(20)} refs/heads/{pk()}-{ri(1,99)}",
    ]
    return [dict(loc="CODE", kind="code", carrier="code", text=R.choice(gens)(), spans=[]) for _ in range(n_out)]

def build(split, n_person, n_neg, n_addr, n_code, name_pool=None, tech=None):
    R = random.Random("kakure-v2-" + split); recs = []
    for loc in LOCS:
        recs += persons(R, loc, split, n_person, name_pool) + addresses(R, loc, split, n_addr) + negatives(R, loc, split, n_neg, tech)
    recs += code_negs(R, split, n_code)
    for r in recs:
        for s, e, _ in r["spans"]: assert 0 <= s < e <= len(r["text"])
    return recs

def selfcheck():  # fails if any pool or template leaks across splits
    flat = lambda x: [x] if isinstance(x, str) else [z for y in (x.values() if isinstance(x, dict) else x) for z in flat(y)]
    for i, a in enumerate(SPLITS):
        for b in SPLITS[i + 1:]:
            for loc in LOCS + ["HI_LAT"]:
                for x, y in zip(names(loc, a), names(loc, b)): assert not set(x) & set(y), (a, b, loc)
            assert not set(flat(T[a])) & set(flat(T[b])), (a, b, "templates")
            assert not set(flat(STRUCT[a])) & set(flat(STRUCT[b])) and not set(ADDR_STRUCT[a]) & set(ADDR_STRUCT[b])
            assert not {t.lower() for t in TECH[a]} & {t.lower() for t in TECH[b]}, (a, b, {t.lower() for t in TECH[a]} & {t.lower() for t in TECH[b]})
            assert not set(part(FUNCS_ALL, a, "fn")) & set(part(FUNCS_ALL, b, "fn")) and not set(PKG[a]) & set(PKG[b])
    for loc in LOCS:
        for s in SPLITS: assert min(map(len, names(loc, s))) >= 12, (loc, s, [len(x) for x in names(loc, s)])

if __name__ == "__main__":
    selfcheck()
    split, out = sys.argv[1], sys.argv[2]
    n = [int(x) for x in sys.argv[3:7]] or {"dev": [300, 300, 100, 300], "test": [420, 420, 160, 400], "test2": [420, 420, 160, 400]}[split]
    recs = build(split, *n)
    with open(out, "w", encoding="utf-8") as fh:
        for r in recs: fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    from collections import Counter
    print(split, "records:", len(recs), dict(sorted(Counter((r["loc"], r["kind"]) for r in recs).items())))
    print(split, "name pool sizes (given, family):", {loc: tuple(map(len, names(loc, split))) for loc in LOCS + ["HI_LAT"]})
