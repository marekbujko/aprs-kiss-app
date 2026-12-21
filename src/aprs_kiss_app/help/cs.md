# Nápověda

## Začínáme

Při prvním spuštění provede základním nastavením **průvodce** ve čtyřech krocích: značka, poloha (souřadnice, lokátor,
výběr na mapě nebo GPS), připojení (internet APRS-IS s doporučeným serverem, TNC nebo obojí) a tlačítko **TX**: přes
rádio aplikace vysílá, jen když je TX vpravo nahoře zapnuté (po startu je vypnuté). *Přeskočit* nechá vše na
Nastavení, jak je popsáno níž. Později jde průvodce spustit znovu v *Nastavení › Stanice › Spustit průvodce znovu*.
Přecházíš z jiného počítače nebo telefonu? Už v prvním kroku je **Obnovit ze zálohy…** – vrátí nastavení, zprávy i
vše ostatní.

Mapa se otevře tam, kde jsi ji naposledy nechal, ve stejném měřítku (s běžícím trackerem na tvé poloze). Poprvé
a bez známé polohy se otevře nad zemí, kterou má nastavené zařízení.

1. **Značka.** V *Nastavení › Stanice* vyplň svou volací značku a ulož. Bez ní aplikace nic nedělá (pole je
   orámované červeně, dokud není uložená).
2. **Spojení s rádiem.** V *Nastavení › Připojení k TNC* vyber, jak je TNC nebo rádio připojené: síť (KISS přes TCP),
   USB / sériový port, Bluetooth, Bluetooth LE, zvukový modem Direwolf (na počítači) nebo Data2G. Kontrolka **TNC**
   v horní liště zezelená, jakmile je spojení navázané.
3. **Poloha.** V *Nastavení › Stanice*, ve svém profilu: zadej ji (stupně, např. 49.7458 a 13.3772), tlačítkem
   *Vybrat na mapě* (přibliž, klepni na místo, OK), vezmi ji z GPS (telefon, USB GPS), nebo podrž prst (pravé
   tlačítko myši) na mapě › *Nastavit jako moji polohu*.
4. **Vysílání.** Je ve výchozím stavu **vypnuté** – aplikace jen poslouchá. Tlačítko **TX** v horní liště ho zapne;
   vysílat smí jen držitel radioamatérského oprávnění.
5. **Internet (APRS-IS)** je volitelný: *Nastavení › APRS-IS*. Bez rádia funguje aplikace i jen přes internet.

Všechna nastavení najdeš rychle polem **Hledat v nastavení** nahoře v Nastavení (např. „heslo“, „zvuk“, „digipeater“).

## Horní lišta

- **Název aktivního profilu** (jeho značka, pokud ho nepojmenuješ) s jeho ikonou. Pod ním malým písmem: značka
  s SSID (pod vlastním názvem) a vedle ní **stav Mic-E** profilu – nebo, když neposílá Mic-E, začátek jeho
  **komentáře k poloze**, kolik se ho vejde.
  Klepnutím se přepne profil (každý s vlastním názvem, SSID, ikonou, komentářem a trackerem) – od té chvíle jde
  všechno pod vybraným; *Upravit profily* tam otevře Nastavení › Stanice.
- **Kontrolky TNC, IS, GPS** svítí zeleně, když fungují. Klepnutí (na počítači najetí myší) řekne jejich stav.
  IS na vteřinu zčervená, když něco odchází na internet.
- **Tlačítko polohy**: **klepnutí rovnou pošle polohu** (rádiem, když je zapnuté vysílání, internetem, když je
  zvolený). **Podržením** (nebo pravým tlačítkem) se otevře jeho menu: *Poslat polohu teď*, spustit nebo zastavit
  **tracker** (▶ / ■), upozornění a nastavení trackeru; klepnutí kamkoli mimo menu ho zavře.
  NOUZE jde zapnout jen se skutečnou značkou (ne N0CALL ani prázdnou) – pomoc musí vědět, kdo volá. Mapa a horní
  lišta mají popisky pro čtečky obrazovky (TalkBack, VoiceOver).
- **TX**: zapíná a vypíná vysílání. Červený rámeček = vysílání zapnuté, celé červené = rámec právě odchází do éteru.
- **ⓘ** (na počítači) *O aplikaci*: verze, novinky, zkopírování protokolu pro hledání chyb. Na telefonu je
  *O aplikaci* i *Nápověda* na konci menu ☰.

## Menu

Obrazovky jsou ve dvou podbarvených sekcích: **APRS** (Mapa, Zprávy, Stanice a **Ostatní**: Nástěnka, Výstrahy, APRS Thursday, APRS OTA,
*Kdo mě slyší*, *Analýza sítě* a *Moje APRS objekty*) a
**Packet Radio** (Terminál, Chat, MesNet, Soubory, Monitor, BBS SERVER, TAK). Nastavení je vždy na konci. Na telefonu se menu
vysouvá tlačítkem ☰; na počítači je to pruh vlevo (v *Nastavení › Vzhled* jde schovat za ☰ i na počítači). Na počítači
aplikaci ukončí *Ukončit* dole v menu (nejdřív se zeptá, jako při zavření okna). Na telefonu a tabletu je *Ukončit*
také: zavře spojení s TNC, GPS a internetem, vše uloží a aplikaci ukončí – se zapnutým *Běžet na pozadí* by ji telefon
jinak nechal běžet i po odchodu z ní.

## Mapa

### Tlačítka mapy
- **Hledat** (lupa): pod lištou se otevře pole; od třetího znaku mapa ukazuje jen stanice a objekty, jejichž značka
  nebo název text obsahuje – ze všech na mapě, ne jen z výřezu – s počtem nalezených, a ukáže je všechny (jen se
  posune, když se vejdou do současného zoomu, jinak se oddálí). Křížek nebo gesto zpět hledání zavře a mapa se vrátí,
  kde byla; klepnutí jinam ho nezavře.
- **Vycentrovat na mě**, **přiblížit / oddálit**, **kompas**, měřítko. Klepnutí na kompas přepíná *sever nahoře* a
  *směr jízdy nahoře* (podbarvený): když běží tracker a jedeš (od 5 km/h), mapa se natáčí tak, aby směr jízdy byl
  nahoře, jako v navigacích; ve stání zůstane natočená. Značky a popisky zůstávají vodorovně.
- **Zdroj mapy**: OpenStreetMap, topografická OpenTopoMap, **základní offline mapa** (hranice, silnice, obce, hory –
  funguje bez internetu) a tvoje **importované mapy**. Když vypadne internet, mapa se na offline přepne sama.
- **Filtr** (trychtýř): jen meteostanice, jen jedoucí stanice, jen převaděče, jen výstrahy – libovolně
  kombinovatelné; **Zobrazovat objekty** (když ho odškrtneš, všechny APRS objekty z mapy zmizí); **Skrýt
  neověřené stanice** (bez hesla, např. meteostanice CWOP; i v *Nastavení › APRS-IS*). Ve stejné nabídce **jak daleko**: stanice z internetu do 20/50/100 km a z rádia do 20/50/100 km nebo bez omezení.
- Tlačítka na liště: *Stanice z internetu*, **hodiny** – jak staré stanice ukazovat (slyšené za posledních 30 min, 1, 2,
  6 nebo 24 h, nebo všechny; výchozí 2 h, platí i pro seznam Stanice; v témže menu
  *Zeslabit stanice neslyšené* 15 min až 6 h: zůstanou na mapě bledé, dokud nezmizí, a po dalším zachycení mají
  zase plnou barvu; na začátku nikdy a nouzová stanice nebledne; ocásek bledé stanice je čárkovaný a slabší),
  *Ocásky* (kudy stanice jely: vypnuto, nebo posledních 15 či 30 min, 1, 3, 6, 9, 12 nebo 24 h; výchozí 30 min;
  každá stanice má ocásek vlastní barvy, podle značky pokaždé stejné).
  V nabídce zdroje mapy navíc *Tlumená mapa* (stanice víc vyniknou), *Teplota z okolí*, *Meteoradar* (déšť nad online
  mapou: v USA NEXRAD, jinde LibreWXR (v Evropě radary OPERA), jeho čas v rohu; pod ním *Sytost radaru*, 10–90 %, aby byly vidět i silnice), *Počet bodů na mapě* a
  *Legenda*.
- Nabídky zůstávají otevřené, dokud v nich vybíráš; zavře je klepnutí mimo ně nebo zpět.

### Na mapě
- **Klepnutí na stanici** otevře její detail. Klepnutí na **vlastní stanici** ukáže *Kdo mě slyší*.
- **Podržení prstu / pravé tlačítko** na libovolném místě: souřadnice a lokátor (kopírovat), *Měřit vzdálenost
  odsud*, *Vzdálenost od mé polohy*, *Navigovat sem*, *Sdílet tuto polohu*, poslat polohu nebo lokátor do zprávy či
  chatu, *Nastavit jako moji polohu*, *Umístit APRS objekt sem*, *Přesunout objekt sem*.
- **Barva štítku** říká, odkud za poslední hodinu přišly pakety stanice: **zelený** jen rádiem, **světle zelený** rádiem
  i z internetu, **bílý** jen z internetu; tvoje vlastní stanice má štítek **červený** a sledované značky **modrý**, oba s bílým písmem (legenda v seznamu Stanice). Vypíná se v *Nastavení › Vzhled* › *Barevné štítky*.
- **Rádiové cesty** (nabídka mapy): *Stanice slyšené přímo* – zelené čáry od tebe ke stanicím, které tvoje rádio
  slyšelo bez digipeateru (za poslední hodinu); *Pokrytí digipeaterů* – od každého digipeateru čáry v jeho barvě ke
  stanicím, které zopakoval jako první (kam dosáhne); *Cesty paketů* – paket, který přišel přes digipeatery, ukáže
  na pár sekund svou cestu hop po hopu.
- **Přelety ISS** (nabídka mapy): kdy ISS přeletí nad tebou v příštích 48 hodinách (nad 10°), jak vysoko a odkud kam;
  jestli je právě nad obzorem. ISS opakuje APRS na **145,825 MHz s cestou ARISS**: *Poslat polohu přes ISS* (jen
  rádiem, se zapnutým TX) a *Naladit 145,825 MHz* (rádia s KISS příkazem pro kmitočet). Dráha z CelesTrak, jednou denně.
- **Trasa do souboru**: v kartě stanice *Další › Uložit trasu jako GPX / KML*; vlastní trasu z GPS v okně *Kdo mě
  slyší › Moje trasa (GPX)*: posledních 24 hodin, každý zaznamenaný bod (jeden na 15 m), ne zjednodušená trasa z mapy.
- **Kde by pohybující se stanice teď byla** (odhad podle kurzu a rychlosti, jak ho kreslí Xastir): z poslední polohy
  stanice, která udala kurz a rychlost, vede **tečkovaná čára** k **vybledlému symbolu** tam, kde by teď měla být, a
  **čárkovaný oblouk** přes ten symbol, kolem poslední polohy, ukazuje, jak nejistý odhad je – s časem se rozšiřuje
  (čtvrtkruh každých 5 minut, půlka na každou stranu od kurzu). Najetí na vybledlý symbol (na telefonu podržení prstu) řekne, čí je a jak starý. Ukazuje se
  10 minut po poslední poloze; stanice stojící, bez kurzu nebo s nepřesnou (zastřenou) polohou žádný odhad nemá.
- **Stanice blízko u sebe**: při přiblížení (měřítko 500 m a méně) se ikony, které by se překrývaly, rozestaví kolem
  skutečného místa a šedá čára s tečkou ukazuje, kde stanice doopravdy je. V *Nastavení › Vzhled* › *Rozestavit
  překrývající se stanice* jde vypnout: každá ikona je pak přesně na své poloze, i přes sebe. Klepnutí na ikony ležící
  přes sebe nabídne seznam všech stanic na tom místě.
- **Mřížka lokátorů (QTH)** v nabídce mapy (mráček): slabé červené čáry lokátorů Maidenhead a název každého
  čtverce v jeho rohu – pole (JN), čtverce (JN69) a při přiblížení malé čtverce (JN69qr), čím blíž, tím jemnější.
- **Co je na štítku** pod značkou, se volí v *Nastavení › Vzhled* › *Štítky stanic*, pro všechny stanice stejně: rychlost a směr („45 km/h ↗“), výška, počasí (teplota, jako dřív) a před jakou dobou byla stanice slyšet („12 min“); jen co stanice sama posílá. *Šipka směru u stanice v pohybu* dá malou červenou šipku k symbolu stanice, která byla za poslední půlhodinu slyšet v pohybu (symbol se neotáčí).
- **Ikony stanic** jsou ze standardní sady aprs.fi (stejné jako na aprs.fi a ve většině APRS programů). Kdo chce zpátky dřívější emoji na bílém kolečku, vypne v *Nastavení › Vzhled* *Ikony APRS (aprs.fi)*.
- **Slyšené stanice se pamatují**: po restartu nebo aktualizaci se vrátí ty slyšené za poslední den.
- **Štítky se nepřekrývají**: stanice blízko sebe se rozestoupí a tenká čára ukazuje, kde opravdu jsou.
- **Převaděče** mají ve štítku kmitočet (2 m zeleně, 70 cm purpurově), **meteostanice** teplotu, stanice
  v **nouzi** jsou červené.
- Řádek **Na mapě: N** pod tlačítky – klepnutím počet značek, nejbližší a nejvzdálenější stanice.
- **Teplota z okolí**: průměr meteostanic do 20 km; klepnutím se ukáže, ze kterých stanic.
- **Okénko naposledy slyšené** (*Nastavení › Aplikace*, vypnuté, dokud si ho nezvolíš): poslední slyšená stanice
  nebo objekt v levém dolním rohu mapy jako u Kenwoodu – jak daleko a kterým směrem, její rádio, rychlost, komentář a kudy přišla.
- **Když běží tracker**, mapa tě sleduje jako navigace; po posunutí se po 15 s vrátí sama (tlačítko *Zpět na mě*). Kolečko s pauzou na konci tlačítka odpočet zastaví: mapa zůstane, kde je, dokud neklepneš na ▶ (odpočet začne znovu) nebo na *Zpět na mě*.

## APRS objekty

Objekt je místo pod vlastním jménem – převaděč, akce, sraz, stanoviště. Na ostatních mapách i na aprs.fi se ukáže
samostatně, ne jako tvoje stanice.

- **Nový objekt**: podrž prst na mapě › *Umístit APRS objekt sem*. Jméno (nejvýš 9 znaků), ikona (stejný výběr jako
  pro tvoji stanici, s hledáním a překryvem), komentář; u
  převaděče kmitočet, tón (CTCSS) a posun ve standardním zápisu `145.600MHz T088 -060`.
- **Před odesláním**: *Jak ho uvidí ostatní* dole v dialogu ukazuje jeho symbol, jméno a štítek tak, jak je
  ukážou ostatní mapy (přečtené zpátky z paketu, který se vyšle), i samotný paket. *Náhled na mapě* ho nakreslí na
  mapu s oranžovým kroužkem – tvar oblasti čárkovaně – a nic se neodešle; *Zpět k objektu* vrátí do dialogu se
  vším, jak jsi to nechal.
- **Kudy a jak často**: rádiem, internetem nebo obojím; hned po vytvoření, znovu po 1 a 5 minutách, pak každých
  10 minut až 2 hodiny (objekt jen na internetu může jít i každých 5 minut).
- **Platnost od – do**: objekt se může začít vysílat až v určitý den a sám skončit (kalendář se řídí zemí: týden
  od pondělí nebo neděle, formát data podle *Nastavení › Aplikace*).
- **Moje APRS objekty** (Menu › Ostatní, nebo v nabídce po podržení prstu na mapě): seznam až 20 objektů, každý
  s **přepínačem** – připrav si jich víc a vysílej jen ty, které právě potřebuješ.
- **Změnit / přesunout / smazat**: klepni na objekt na mapě. Smazaný objekt se několikrát vyšle jako zrušený, takže
  zmizí i z ostatních map.
- **Vlastní meteostanice** (počítače): dej objektu soubor **WXNOW.TXT**, který pro APRS zapisuje program tvé
  meteostanice (Cumulus, Weather Display, WeeWX, Meteobridge…), a pojmenuj ho třeba `ZNACKA-WX`. Při každém odeslání
  se počasí načte čerstvě ze souboru a pošle se se symbolem počasí – na ostatních mapách i na aprs.fi se ukáže jako
  meteostanice s větrem, teplotou, srážkami, vlhkostí a tlakem. Soubor neaktualizovaný 30 minut se neposílá
  (program stanice přestal běžet); dialog ukazuje, co v souboru právě je. Rádiem stačí jednou za 10 minut i méně
  často.
- **Plošné objekty** (APRS 1.2, kapitola 11): zaškrtni v dialogu objektu *Plošný objekt* a místo bodu se pošle
  tvar – kruh, elipsa, obdélník nebo trojúhelník, prázdný nebo vyplněný, případně čára (dolů a doprava nebo dolů
  a doleva) s koridorem na každou stranu, v jedné z 8 barev, jasné nebo tmavé. Velikost zadáš ve svých jednotkách
  vzdálenosti; poloha je střed kruhu či elipsy, pravý dolní roh obdélníku či trojúhelníku, dolní konec čáry.
  *Náhled na mapě* ho nakreslí čárkovaně, ještě než se cokoli odešle. Velikost se posílá po krocích (malé jemné,
  velké hrubé: 1 km odejde jako 1,19 km, 2 km jako 1,85 km), koridor v celých mílích; pod každou velikostí *odešle
  se jako* ukazuje, co nakreslí ostatní.
  Velikost se posílá zaokrouhlená (dvě číslice), nejpřesněji u malých oblastí; největší má asi 700 km. Vyplněné
  tvary používej střídmě: zakryjí mapu pod sebou.
- **Oblasti od ostatních** se na mapě kreslí v jejich barvách (vyplněné napůl průhledné); klepnutí dovnitř nebo na
  čáru ukáže jméno, tvar, velikost a vlastníka. Z mapy zmizí jako ostatní objekty: po zrušení nebo když zestárnou.
- Jiné programy mohou objekty spravovat přes **API** (*Nastavení › API pro jiné programy*).

## Zprávy

- **Konverzace** s barevným kolečkem a počtem nepřečtených; filtr *Vše / Nepřečtené*, **hledání** ve značkách i
  textu, *⋮ › Označit vše jako přečtené*.
- **Psaní**: pole přes celou šířku, pod ním volba cesty (rádio / internet), poloha a **šablony**, počítadlo a
  *Odeslat* – stejně všude, kde se píše zpráva (chat, terminál, APRS Thursday, APRS OTA, GeoChat). **Šablony**: vlastní
  připravené texty s {me}, {call}, {grid}, {dist}, {time}, {utc}, {date}, {greeting}; *Spravovat šablony…* pod
  tlačítkem nebo v Nastavení › Zprávy. Ve výpisu jsou oddělené dny (*Dnes*, *Včera*, datum).
- **Nová zpráva**: kulaté **+**. Zpráva se opakuje, dokud ji druhá strana nepotvrdí; u zprávy je vidět stav doručení:
  🕓 čeká, ✓ odesláno, 📡 **zopakoval digipeater** (aplikace slyšela svou zprávu zpátky – je na cestě; najetím ukáže
  který a kolik bylo pokusů), ✓✓ doručeno, ⛔ odmítnuto, ⚠ nedoručeno. Rozestupy opakování (výchozí 30, 60, 120,
  240 s) jdou změnit v *Nastavení › Zprávy › Opakování zpráv*.
  Delší text odejde jako více zpráv (1/2, 2/2…). Když protistanice zprávu potvrdí, ozve se krátké „ding-ding“
  (*Nastavení › Upozornění*).
- **Zrušit čekající**: dokud se zprávy stanici ještě opakují, *Zrušit čekající (n)* nad konverzací je všechny zastaví;
  ukážou se jako zrušené (potvrzení, které ještě přijde, označí zprávu jako doručenou).
- **Nepotvrzeno**: tvoje zpráva, na kterou po všech opakováních nepřišlo potvrzení, má červený rámeček, nápis
  *Nepotvrzeno* a tlačítko *Znovu odvysílat* (i po restartu); konverzace má v seznamu červenou značku.
- **Akce se zprávou** (⋯ u ní): *Znovu odvysílat* pošle tvou zprávu znovu s jejím vlastním číslem a opakuje ji, dokud
  nepřijde potvrzení – stanice, která ji už má (ztratilo se jen potvrzení), ji jen potvrdí znovu a nezobrazí dvakrát;
  *Upravit* vloží její text do pole zprávy k úpravě a odeslání; *Zrušit odesílání* zastaví opakování té, která ještě
  čeká.
- **Čísla zpráv** jsou v novém formátu specifikace APRS (APRS 1.2, kapitola 14, „New Message Number Format“): dva
  znaky a „}“ (`{0A}`); když protistanice formát zná také, nese každá tvoje zpráva i číslo její poslední zprávy
  (`{0B}3F`) – potvrzení zdarma. Její potvrzení zdarma potvrzují tvoje zprávy a její zprávy se potvrzují přesně tak,
  jak přišly (`ack3F}0A`). Stanic, které formát neznají, se to nijak nedotkne.
- **Bez diakritiky**: rádia jako mnohé Kenwoody a Yaesu háčky a čárky zkomolí. *Nastavení › Zprávy › Posílat zprávy
  bez diakritiky* pošle „Děkuji“ jako „Dekuji“ (i nástěnku, APRS Thursday a OTA).
- **Skupiny zpráv**: když si je zapneš v *Nastavení › Zprávy* (např. ALL, QST, CQ; ve výchozím stavu žádné), čtou se i zprávy pro ně, každá
  skupina ve vlastní konverzaci pod svým jménem, označená ikonou skupiny; nad každou zprávou stojí její odesílatel –
  klepnutím se otevře panel jeho stanice. Co napíšeš v konverzaci skupiny, jde celé skupině. Začít novou: **+** a
  skupina pod *Nebo skupině*. Zprávy skupinám se nikdy nepotvrzují; zpráva, kterou skupině pošleš, jde jednou, bez
  čísla zprávy.
- **Rádiem / internetem**: dvě ikony u pole zprávy (ručka a zeměkoule), jedna nebo obě; volba se pamatuje.
- **Poloha ve zprávě**: vlastní poloha nebo místo vybrané na mapě, jako souřadnice nebo lokátor. Poloha napsaná ve
  zprávě se otevře na mapě. Stanice zmíněné v textu nabídne malé tlačítko u zprávy.
- **Spot**: ohlášení aktivace SOTA, POTA, WWFF, GMA, hradů, majáků… přes APRS2SOTA, Camillu nebo APSPOT.
- **MAIL** (aprs.wiki/mail) ve Službách: pošta a skupiny mezi stanicemi APRS (@ZNAČKA text, APRSM, del, join).
- **APRS nety** (ve Službách › Sítě a skupiny): seznam netů z aprsnets.com – které právě běží, kolik je přihlášených, kdy začíná
  další. *Přihlásit se* připraví zprávu netu do konverzace (místo „tvého města“ doplní lokátor), stačí ji odeslat.
- **Služby**: služby APRS, které odpovídají na zprávu, ve skupinách – Stanice (FIND, WHOIS, ECHOMY), Počasí (WXNOW,
  WXBOT, meteorologická stanice: počasí na tvé poloze nebo ve městě, zemětřesení poblíž, KV pásma), Čas a obloha (UTC, přelety satelitů), Převaděče (REPEAT), Pošta (EMAIL-2, MAILMY, MAIL, QRX, Winlink) a Sítě
  a skupiny (aprsnets.com, ANSRVR, CQSRVR). Každá má řádek popisu, podrobnosti pod ⓘ a všechny své příkazy: klepnutím se
  jednoduchý příkaz vloží do zprávy; příkaz s parametry (…) otevře malý formulář – slova, která služba zná, k výběru
  (den a druh předpovědi u WXBOT, pásmo a vlastnosti u REPEAT…) a pole pro zbytek (místo, značka, adresa) – se zprávou,
  jak odejde, a její délkou. FIND a WHOIS nabízejí i stanice, kterým jsi nedávno psal. V konverzaci se službou jsou její příkazy
  tlačítka nad polem zprávy.
- **Winlink přes APRS (WLNK-1)**: přihlášení jedním tlačítkem (heslo v *Nastavení › Zprávy*; do éteru jdou jen tři
  jeho znaky), seznam, čtení, odpověď a psaní e-mailů.
- **Notifikace**: na Androidu i na pozadí, na počítači když okno není vepředu.

## Nástěnka

APRS zprávy pro všechny: bulletiny BLN0–9 (novinky na pár hodin), oznámení BLNA–Z (akce na dny) a skupinové
bulletiny. Z rádia vždy, z internetu od stanic do zvolené vzdálenosti. **Vlastní bulletin**: číslo, text a jak dlouho
(1–48 h) – aplikace ukáže, kolikrát půjde do éteru, a opakuje ho sama.

## Výstrahy

Výstrahy americké meteorologické služby (NWS) na vlastní obrazovce, aby nezahltily bulletiny: varování (červeně),
hlídky (žlutě) a upozornění (modře) pro NWS-WARN, NWS-WATCH, NWS-ADVIS…, jejich zrušení a plné texty pro SKY a kód
úřadu (SKYFWD). U každé je vidět, kdy končí; mapa vykreslí její okresy a zóny. Vzdálenost (tlačítko filtru) je stejná
jako na Nástěnce, měřená k nejbližší oblasti výstrahy. Když je *Nastavení › Výstrahy počasí (NWS)* vypnuté, jsou to
obyčejné bulletiny na Nástěnce.

## APRS Thursday

Čtvrteční síť #APRSThursday přes ANSRVR: zapojení jedním tlačítkem, zprávy skupiny zvlášť (mimo běžné Zprávy), kdy
začíná další kolo, odhlášení. Rádiem, internetem nebo obojím.

## APRS OTA

**APRS On The Air** (aprsota.org): jedna stanice vysílá „operaci“ z kopce, parku nebo odkudkoli a ostatní ji volají
APRS zprávami přes bota **OTA**, který každé spojení zapíše a ukáže na mapě webu. Bez účtu.

- **Kdo vysílá** otevře okno s operacemi v éteru: značka, lokátor, vzdálenost od tebe, kolik minut zbývá a popis.
  Starší seznam (víc než 5 minut) se při otevření sám obnoví, jinak tlačítkem *Obnovit*. ⓘ u operace se zeptá na
  podrobnosti. Operace, se kterými už máš QSL, jsou na konci se zelenou fajfkou *Spojeno*. Body se počítají za každou
  operaci zvlášť: stanice, kterou máš v deníku z dřívější operace, má jen šedé *v deníku 29.11.* a nové spojení
  se počítá znovu. *Volat* okno zavře.
- **Zvoneček** v záhlaví zapne upozornění na nové operace na 12 hodin (pak se samo vypne): každých 30 minut se
  aplikace (přes internet, ne rádiem, aby bot nebyl zahlcen) zeptá, kdo vysílá, a na operaci, se kterou ještě nemáš spojení, upozorní notifikací – i na pozadí. Notifikace sama
  zmizí, když operace skončí nebo když s ní uděláš spojení, takže ráno nečekají staré.
- **Nahrát do QRZ / eQSL** v deníku pošle spojení, která tam ještě nejsou, do deníku na QRZ.com (jeho API klíč;
  vyžaduje předplatné QRZ) nebo na eQSL.cc, s pásmem, které vybereš (2 m nebo 70 cm) – nahrávej jen spojení udělaná
  rádiem na tomto pásmu. Přihlášení: Nastavení › *Online deníky*. Nahrané spojení má značku *QRZ ✓* / *eQSL ✓*.
- **Deník** má tlačítko *Export do ADIF*: soubor .adi pro jiné deníky (časy v UTC, druh provozu PKT, aktivita
  SIG APRSOTA; značky bez SSID, pásmo jen když si vybereš *Pásmo 2 m* – spojení mohlo jít přes internet a frekvence APRS se liší podle
  regionu, proto bez frekvence).
- **Deník** (kniha nahoře vedle ⓘ) si pamatuje každé spojení natrvalo: QSL od operace, kterou jsi volal, i QSL, které
  jsi poslal na své operaci, s časem, lokátorem a vzdáleností. Nahoře je statistika (spojení, kolikrát jsi volal, na
  svých operacích, různých stanic, dnes, nejdelší spojení) a ocenění, která ti bot udělil.
- **Volat** pošle `CHASE` s krátkým pozdravem. Bot pak chce tvoji polohu: aplikace ji pošle sama (*Poloha odeslána*).
  Nahoře pak vidíš *Voláš … · čekáš na QSL*, dokud ti vysílající stanice nepotvrdí spojení.
- **Vysílat operaci** pošle `HOST` s popisem a poloha jde sama, jen **rádiem** (pravidlo č. 3: kdo operaci vede,
  vysílá i přijímá rádiem). Musí být zapnuté vysílání. Operace trvá 60 minut, každé spojení přidá čas, nejvýš 2 hodiny.
  Během ní: **+30 min** (`STAY`), **Čekající** (kdo čeká na tvoje QSL), u každého **QSL** a **Ukončit** (`DONE`
  s rozloučením do logu).
- Dole je celá výměna s botem a pole pro jakýkoli příkaz (`PING`, `HELP`, `INFO`, `BLAST`, `PLAN`…), s volbou rádio /
  internet. Bot odpovídá jedné značce jen tak často; aplikace příkaz, na který by neodpověděl, nepošle a řekne, za
  jak dlouho to jde znovu.
- **Nepřečtené**: co bot pošle, když nemáš APRS OTA otevřené (chaser na tvé operaci, QSL, ocenění…), se počítá
  v menu – u APRS OTA, u *Ostatní* a na telefonu i na ☰ – dokud APRS OTA neotevřeš. Seznamy operací se nepočítají.

## Stanice

**Hledání**: lupa otevře pole s křížkem (zavře se jen křížkem nebo gestem zpět). Seznam stanic slyšených rádiem nebo viděných na internetu: vzdálenost, směr, jak byla slyšet, **zařízení**
(Kenwood TH-D75, APRSdroid… podle databáze APRS zařízení), ikona a komentář. Řazení podle času, vzdálenosti nebo
značky, hledání, legenda barev. **Detail stanice**: poslední paket, cesta, počasí, rychlost a výška, *Ukázat na
mapě* (mapa se na stanici posune a kolem ní pětkrát zabliká červený kroužek), *Poslat zprávu*, katalogy značek (QRZ.com, HamQTH, QRZCQ, aprs.fi). **Sledovat**: trasa stanice je na mapě
vždy, i když jsou ocásky vypnuté – snadno tak sleduješ jen pár stanic. **Barva trasy** (pod ⓘ): vlastní barva stanice
(značka A, podle její značky), nebo jiná z palety; sama barva už trasu na mapě nedrží (stanice, kterým byla barva
dána dřív, mají Sledovat zaškrtnuté).

**Grafy** (tlačítko s křivkou v hlavičce detailu, jen když je co kreslit): počasí meteostanice za posledních 24 hodin
(teplota, vlhkost, tlak, vítr, nárazy, srážky) a telemetrie stanice (kanály s názvy a jednotkami, které stanice sama
posílá). Kreslí se z toho, co aplikace za den slyšela; uloží se se stanicemi a vydrží restart.

**Cesta paketu na mapě** (v detailu stanice pod *Další*): kudy přišel její poslední paket – stanice, digipeatery, které ho opakovaly, iGate a ty – jako čára přes ty, jejichž polohu známe, a celá cesta slovy dole na mapě (neznámé v závorce) i s délkou. Křížek ji skryje.

**Dotazy APRS**: v detailu stanice pod *Další* se jí můžeš zeptat na polohu (?APRSP), stav (?APRSS) nebo koho slyší
napřímo (?APRSD); odpověď přijde do Zpráv, poloha na mapu. *Další
dotazy…* tamtéž (a v *Analýze sítě*, rádiem po cestě zpět) nabídnou zbytek cílených dotazů specifikace APRS
(APRS 1.2, kapitola 15): kudy k ní jde tvůj paket (?APRST), její objekty (?APRSO), zprávy, které tam na tebe čekají (?APRSM), a zda slyšela stanici –
tebe, nebo napsanou (?APRSH ZNAČKA); klepnutí jeden pošle a zavře je. Dotaz odejde jednou, bez čísla zprávy
(nikdo ho nepotvrzuje: odpovědí je odpověď sama); stanice, která nemá co hlásit nebo dotaz nezná, neodpoví.
Tlačítko s megafonem nad seznamem se zeptá všech kolem rádiem: *Stanice kolem* (?APRS? – pošlou polohu),
*iGaty kolem* (?IGATE?) a *Meteostanice kolem* (?WX?) – každý nejvýš jednou za 5 minut. Na dotazy jiných aplikace sama odpovídá (lze vypnout v *Nastavení › Zprávy*),
s náhodným zpožděním a omezeně, aby nezahltila kanál.

## Kdo mě slyší

Menu › Ostatní › *Kdo mě slyší*, nebo klepnutí na vlastní stanici na mapě. Za poslední hodinu nebo den: které
**digipeatery** opakovaly tvé pakety a které **iGaty** je poslaly na internet, kolikrát, kdy naposledy, jak daleko a
kterým směrem; a tvé poslední pakety, každý s tím, kdo ho předal (nebo „nikdo neslyšel“). Počítá se jen to, co
odešlo rádiem.

## Analýza sítě

Menu › Ostatní › *Analýza sítě*. Za poslední 1, 6 nebo 24 hodin: kudy k tobě slyšené stanice docházejí – **přímo
rádiem**, **rádiem přes digipeatery**, rádiem, ale z **iGate** (po cestě internet), nebo **jen z internetu** (vysílají
jinde, nebo vůbec). Bez internetu zbydou jen první dvě skupiny. Níže digipeatery, které přinášejí nejvíc stanic, a
stanice každé skupiny; klepnutí otevře stanici, ⋮ se jí zeptá (poloha, status, koho slyší, trasa) rádiem po
**cestě zpět** – přes její digipeatery obráceně. *Uložit jako CSV* uloží seznam. Vždy jde o to, co slyší tvoje
stanice. Vlastní skripty dostanou totéž přes API (*Nastavení › API pro jiné programy*, docs/API.md).

## Terminál

Packetové spojení (AX.25) s BBS nebo nodem, i přes digipeatery. **Uložené BBS** k výběru, *Nová stanice…*,
průběh pokusů o připojení a *Zastavit připojování*. *Připojení: VARA* vede spojení přes VARA FM nebo Data2G
(*Nastavení › VARA · Data2G*). Příchozí spojení povolíš v *Nastavení › Zprávy*. Když protistanice pošle na samostatném řádku *:BELL* (nebo
*:RING*), aplikace zazvoní a upozorní tě.

- **Slyšeno na packetu** (ikona stožáru): uzly, BBS a spojení slyšené na packetu (ne APRS), s cestou, počtem rámců a
  časem. Klepnutím vyplníš značku i cestu přes digipeatery a můžeš se připojit.
- **Rychlé texty** (blesk vlevo od řádku pro psaní): jedním klepnutím odešleš připravený text, například
  „73 de {me}“. *Upravit rychlé texty…*: jeden text na řádek, {me} je tvoje značka, {remote} protistanice.
- **Záznam do souboru** (disketa): text každého spojení se ukládá do složky `logs` v datech aplikace, soubor na den
  a stanici (`2026-12-01_OK0BBS.txt`).
- **Čeština ze starších BBS**: když stanice nepošle text v UTF-8, aplikace sama pozná kódování (CP852, ISO 8859-2
  nebo Windows-1250), ukáže ho ve stavu spojení a stejným kódováním posílá i tvůj text.

## Chat

Prostý text na CQ, QST, ALL nebo na tvou značku – slyší ho všichni na kmitočtu. Poloha a lokátor jdou poslat
z nabídky mapy.


## MesNet

Chatovací druh provozu z HAM Radio Control od IA5KRO: **soukromé zprávy** s potvrzením
doručení (✓✓; opakují se až třikrát, červená značka = poslat znovu), **skupiny** (⋮ › *Přidat se ke skupině*) a **CQ**.
V nabídce se vybírá chat; 👤+ založí chat se stanicí; 👥 ukáže slyšené stanice s lokátory. ⋮ › *Ohlásit se* pošle
tvůj lokátor do CQ. Rámce MesNet jsou obyčejné AX.25, takže vše obstará TNC: **1200 Bd FM** (např. 144,650 MHz) nebo
**300 Bd na KV** s TNC, které 300 Bd umí (Direwolf, 7,043 MHz USB) – co používáš, nastavíš v ⋮. Robustní režim 62 Bd
a přenos souborů jsou jen v HAM Radio Control (nabídnutý soubor se odmítne a chat to oznámí). Experimentální, stejně
jako provoz sám. Na KV posílá HAM Radio Control s adaptivní rychlostí CQ a zprávy do skupin na
62 Bd a se stanicí neslyšenou hodinu začíná na 62 Bd – TNC nepřijme ani jedno: jeho uživatelé by měli nastavit pevných
300 Bd (pro chat s tebou i pro CQ a skupiny). FM se to netýká.

*Nezávislá implementace podle technického manuálu MesNet: IA5KRO ji nevyvíjel ani neschválil. Kompatibilita s HAM
Radio Control je bez jakékoli záruky. MesNet a HAM Radio Control jsou dílem IA5KRO Alessandra.*

## Soubory

Posílání a příjem souborů přes packet (YAPP, jako BPQ, WinPack, Paxon). Před odesláním odhad času, během přenosu
průběh a zbývající čas; příchozí soubor se nejdřív nabídne; přerušený přenos naváže. **Fotky** se nabídnou zmenšené
v několika velikostech (s časem přenosu každé), ostatní soubory zabalené do ZIP.

## Monitor

Všechny přijaté a odeslané rámce jako na TNC. *Pozastavit*, *Vymazat*, skrýt řádky z internetu; skrýt opakované
kopie (stejný rámec z více digipeaterů do 30 s), vysílání uzlů NODES, BEACON a ID a potvrzovací rámce spojení
(RR, RNR, REJ). TAK a NET/ROM rámce (seznamy
tras uzlů, síťové pakety) jsou dekódované.

**Hledání** (lupa): zobrazí se jen odpovídající řádky, i ty nově příchozí; vymazáním pole (nebo ✕) se zase ukáže
všechno. S vypnutým **trychtýřem** zůstanou všechny řádky a shody se jen zvýrazní; šipky (nebo Enter) skáčou z jedné
na druhou a ukazují *2/10*. Na velikosti písmen nikdy nezáleží.

Kromě prostého textu hledání zná **pole** – `název: hodnota`, mezera za dvojtečkou nepovinná:

- `source:` (`from:`) odesílatel. Bez SSID znamená všechna SSID: `source: N2CALL` ukáže N2CALL, N2CALL-9, …;
  `source: N2CALL-9` jen tuto, `source: N2CALL-0` jen značku bez SSID. U provozu třetí strany (`}`, iGate
  předávající paket z internetu) se počítá i stanice uvnitř.
- `destination:` (`to:`) cíl AX.25 (APRS, APDW17, …) nebo adresát zprávy.
- `path:` (`via:`) digipeater nebo iGate v cestě.
- `type:` position, weather, message, bulletin, object, item, status, telemetry, query, capabilities, thirdparty,
  nmea, other – stačí začátek slova (`type: pos`, `type: wx`, `type: msg`).
- `object:` (`item:`) název objektu nebo itemu: každý paket, který ho nese, ať ho poslal kdokoli. Název s mezerou
  v uvozovkách: `object: "NET 2M"`.
- `port:` `rf` (slyšeno nebo odesláno rádiem) nebo `is` (APRS-IS, internet).

Více podmínek musí platit všechny: `source: N2CALL type: pos` jsou polohy N2CALL. Čárka znamená „nebo“:
`source: N2CALL,N0CALL`. Minus na začátku řádky vynechá: `-type: weather`, `-port: is`. `*` zastupuje libovolné
znaky (`to: APDW*`). Hodnota, které hledání nerozumí (`type: banana`), se ukáže pod polem a dokud se neopraví, nezobrazí
se nic. **Ukázat pakety** (pod *Další* v detailu stanice) otevře Monitor s hledáním této stanice – u objektu nebo
oblasti pakety, které nesou jeho název, ať je poslal kdokoli. Monitor drží jen posledních 500 řádků od spuštění
aplikace, mapa si ale pamatuje poslední paket každé stanice (i po restartu): když už v řádcích není, ukáže se nad nimi
i s časem, kdy byl slyšen.

Karta **Pakety**: každý přijatý a odeslaný rámec v surové podobě; klepnutím se ukáže pole po poli (cíl, zdroj, cesta,
typ, PID, obsah) a **hex výpis**. **Uložit záznam (.pcap)** uloží posledních až 2 000 rámců pro **Wireshark** (ten
AX.25 i APRS dekóduje) – hodí se pro hledání chyb a hlášení problémů. **Otevřít záznam** načte takový soubor zpět jen
k prohlížení; nic z něj se nevysílá ani nezpracovává.

## BBS SERVER

Vlastní packetová BBS na tvé značce (jen na počítači): příkazy W0RLI / MBL / FBB, osobní zprávy a bulletiny, limity
klientů a času vysílání. Dokud běží, je všechno ostatní vypnuté (rádio musí být mimo APRS kmitočet); zapnutí
vyžaduje opsat potvrzovací větu. Podrobně v návodu BBS.md. Když jsou všechny linky obsazené, volající dostane
hlášení „All BBS lines are busy“ a spojení skončí.

Obrazovka má čtyři karty: **Přehled** (kdo je připojený, zprávy, log), **Nastavení** (celé bbs.toml jako formulář:
název, sysop, limity, jak dlouho držet zprávy, kdo se smí připojit, zablokované značky, maják), **Uživatelé** (přidat,
práva sysopa, zablokovat, smazat) a **Soubory** (editor bbs.toml, welcome.txt, help.txt, info.txt a users.toml se
zástupnými znaky a náhledem). Běžící BBS každou změnu hned převezme; soubor s chybou se neuloží.

## TAK

Aplikace jako stanice TAK přes rádio: polohy a GeoChat kompatibilní s ATAK, mapa se stanicemi podle týmu, zprávy
všem nebo jedné stanici. Tým, role a značka v *Nastavení › TAK*. Stejně jako BBS SERVER vypne vše ostatní.

**ATAK s pluginem UV-CORE** (rádia BTECH UV-PRO) posílá vlastní pakety místo protokolu TAK; aplikace jim rozumí
(*Nastavení › TAK*, zapnuté): jeho stanice jsou na mapě a v seznamu, jeho zprávy v GeoChatu, soukromá zpráva se
potvrdí (✓✓ u tvé zprávy = doručeno). Tvoje poloha a zprávy všem jdou v obou formátech, zpráva stanici UV-CORE jen
v jejím. Po zapnutí TAK se aplikace zeptá, kdo je v dosahu. Šifrované pakety pluginu nepřečte (na amatérských
pásmech se nešifruje). Na telefonu vede z GeoChatu zpět na mapu šipka nahoře.

## Navigace a trasy

Žádné vedení po silnicích: **šipka a vzdálenost**, jako při geocachingu.

- **Navigovat v aplikaci**: dlouhý stisk (pravé tlačítko) na mapě › *Navigovat v aplikaci*, nebo v detailu stanice
  (jde za ní, i když se pohybuje – kamarád, doprovodné auto), nebo u bodu trasy. Pruh na mapě ukazuje šipku, jak
  daleko, směr ve stupních a za pohybu i za jak dlouho; k cíli vede přerušovaná čára. Pruh je dole nad měřítkem;
  tlačítko ⛶ v něm drží na mapě tebe i cíl – mapa se sama posouvá a přibližuje, jak se k sobě blížíte (pohnutím
  mapy rukou se to na chvíli zastaví). U stanice pruh ukazuje i stáří její polohy (oranžově, když je starší než
  15 minut) a jak rychle a kam jede. Za pohybu se šipka natáčí podle
  směru, kterým jdeš; ve stání ukazuje od severu (↑ sever). Blízko cíle (30 m) zazní zvuk; ✕ navigaci ukončí, klepnutí
  na pruh ukáže cíl.
- **Trasy (GPX, KML)**: nabídka mapy (mráček) › *Trasy (GPX, KML)…* nahraje soubory GPX, KML a KMZ – trasu závodu,
  výlet kamaráda, záznam z jiného trackeru – i s jejich body (⚑). Každý soubor má **oko**, které ukáže nebo skryje
  celý (bledé oko: ukazuje se jen část), a ⋮ › *Ukázat na mapě* nebo *Smazat*. Rozbalený ukáže své **trasy**
  (stopy a trasy souboru, každá jako čára na mapě) a **Body trasy**. Každá trasa má vlastní oko, svou barvu (klepnutím
  na tečku ji změníš) a ⋮ › *Sledovat*, *Sledovat obráceně* nebo *Ukázat na mapě*; oko Bodů trasy přepne všechny
  a po rozbalení má oko každý bod. Soubory jsou v pořadí nastaveném v *Nastavení › Trasy a značky* (tam vede tlačítko
  nahoře).
  **Klepnutím na trasu v mapě** se otevře její okénko: jak je dlouhá a jak daleko je její nejbližší bod, soubor,
  ve kterém je, s jeho dalšími trasami (klepnutím otevřeš jinou) a body, *Sledovat*, *Sledovat obráceně* a *Skrýt*.
  Okénko klepnutého bodu trasy také říká, ze kterého souboru je. V obou otevře ozubené kolo (⚙) ten soubor
  v *Nastavení › Trasy a značky*.
  Při sledování trasy pruh říká, kolik z ní zbývá, a vede po ní; zvuk a hláška řeknou, když jsi víc než 50 m mimo ni
  a když jsi zase na ní.
- **Jít po její trase**: v detailu stanice – kudy jela (její polohy za poslední hodinu) se stane trasou.
- **Uložit mou cestu jako GPX**: aplikace zaznamenává z GPS, kudy jdeš (poslední týden); okno Trasy uloží poslední
  3 hodiny, den nebo týden jako soubor GPX, aby šli ostatní po tobě.

## Tracker a upozornění

Tracker (▶ v tlačítku polohy) posílá polohu z GPS sám: v pevném intervalu, nebo **chytře** (SmartBeaconing – když
stojíš zřídka, čím rychleji jedeš tím častěji, hned v zatáčce). V *Nastavení › Upozornění* jde zapnout **upozornění
na výstrahy** a **jiné jedoucí stanice** před tebou (bublina a zvuk); *Nastavení › Tracker* nabídne tracker, když to
vypadá, že jedeš.
Naopak když tracker běží a ty **hodinu a půl** stojíš na jednom místě (zhruba do 150 m), aplikace nabídne jeho
vypnutí – jednou za zastávku; na telefonu na pozadí jako upozornění.

## Nastavení › Aplikace

Jazyk (20 jazyků), jednotky (km / mi, °C / °F,
hPa / inHg), **formát data a času** – vše podle systému nebo podle volby. Kontrola nových verzí jednou denně a
nabídka beta verzí pro testery.
Na Raspberry Pi tlačítko nové verze aktualizaci rovnou nainstaluje přes web: balíček se stáhne a ověří, *Instalovat*
ho nainstaluje a stanice se restartuje (asi minutu mimo provoz; nastavení i data zůstanou).

**Okénko naposledy slyšené** (vypnuté, dokud si ho nezvolíš): malé okénko vždy stejné velikosti v levém dolním rohu
mapy s naposledy slyšenou stanicí nebo objektem – jak ho ukazuje rádio Kenwood. Symbol a značka (pod ní rádio nebo program, kterým vysílá,
např. *Kenwood TH-D72*, nebo čí je to objekt), čas, jak daleko a kterým
směrem od tebe (červená šipka), rychlost a kurz, stav Mic-E (*[In Service]*, EMERGENCY červeně), údaje meteostanice (srážky,
teplota, směr a rychlost větru, tlak, vlhkost; --- za to, co neposílá), komentář a cesta,
kudy přišel: digipeatery, které ho předaly (*přes N1CALL-1, N2CALL-1*, nebo *přímo*), a přes internet iGate.
*Podrobnosti* otevřou stanici, *Zpráva* jí napíše (objektu ne). *Stanice slyšené rádiem* nebo *Slyšené rádiem nebo
internetem* (rušné: přes internet přijde stanice každých pár sekund). Ukazují se jen stanice a objekty s polohou
(ne služby jako ANSRVR, slyšené jen podle zpráv). × ho schová do další slyšené stanice.

**Po spuštění** (jen počítač a Raspberry Pi): co aplikace udělá hned po startu – *Jak to bylo naposledy* (výchozí;
tracker, digipeater, iGate i BBS si pamatují, že byly zapnuté), *Tracker*, *Digipeater*, *iGate*, *Digipeater a
iGate* nebo *BBS SERVER*. Tracker, digipeater a BBS zapnou i vysílání; iGate jen tehdy, když posílá zprávy
z internetu do rádia. iGate potřebuje jednou potvrzenou větu o licenci a BBS jednou opsanou potvrzovací větu.
Pro jedno spuštění (zástupce na ploše, automatický start, systemd) jde režim zadat i v příkazové řádce:
`aprs-kiss --start tracker` (nebo `digi`, `igate`, `digigate`, `bbs`, `last`), totéž pro `aprs-kiss-server`, případně
proměnnou prostředí `APRS_KISS_START`. Takové spuštění uložené nastavení nezmění.

**Pozadí a obrazovka**: **Běžet na pozadí** (Android, iOS): příjem, majáky a zprávy běží i se zamčeným
telefonem (víc vybíjí baterii). Android po tu dobu ukazuje notifikaci. iOS nechá aplikaci běžet jen dokud sleduje
polohu, proto svítí modrý ukazatel polohy; kvůli baterii si aplikace od iOS bere jen hrubou polohu (asi 100 m z Wi-Fi
a mobilní sítě, nebo asi 3 km, když poloha přichází z jiné GPS) a GPS zapíná jen když běží tracker nebo navigace.
Na iOS aplikace zatím neukazuje vlastní notifikace: nové zprávy počkají v aplikaci. **Nezhasínat obrazovku**: nikdy, když běží TAK, při
napájení, nebo vždy. *Při napájení* nechá obrazovku svítit jen když je připojené vnější napájení (nabíjí se, je nabito
nebo je na kabelu), hodí se v autě: připojení či odpojení to přepne za běhu (Android, iOS, macOS, Windows, Linux).
Počítač, který to nepozná (bez baterie, prohlížeč), se počítá jako napájený.

*O aplikaci* ukáže verzi, licenci a poděkování.

## Nastavení › Stanice

**Značka** (bez SSID) a tvoje **profily**. Nová instalace začíná jedním, z toho, na co se ptalo první spuštění;
**Přidat profil** přidá další (kopii aktivního, změníš, co se liší). Každý profil má vlastní blok: aktivní je
otevřený, ostatní ukazují název, značku a ikonu – klepnutím se otevřou. Přetažením za úchyt vlevo (⠿) změníš
pořadí; v tom pořadí je ukazuje i seznam v horní liště (po **Uložit**). Každý profil má:

- **Název** (Doma, Auto, Pěšky, Na cestě…), který se ukáže při přepínání. Necháš-li ho prázdný, profil se jmenuje
  podle své značky (např. OK1ABC-9) a ten název se mění s novým SSID nebo značkou; profily ze starších verzí ho
  dostanou stejně.
- **SSID** (s tím, co obvykle znamená: -7 ručka, -9 auto, -10 internet…). Víc profilů může mít stejné SSID: aktivní
  je vždy jen jeden, takže pro ostatní zůstáváš stejnou stanicí a mění se jen ikona, komentář a majáky.
- **Ikona (APRS symbol)**, kterou ostatní vidí na mapě. Klepnutí otevře celou sadu APRS symbolů (primární
  i alternativní tabulku) s hledáním: napiš *auto*, *dům*, *počasí*, *digi* nebo kód jako `/>`. Ikony alternativní
  tabulky mohou nést **překryv** – číslici nebo písmeno přes ikonu (auto s trojkou, digipeater s L); posílá se místo
  znaku tabulky (`3>`), jak říká specifikace APRS 1.2.
- **Komentář** posílaný s polohou (nejvýš 43 znaků).
- **Posílá moji polohu**: *Jen když ji pošlu* (sama nic; tlačítko polohy ji dál pošle jednou); *Maják* – každých
  N minut (nejméně 10), zadanou polohu nebo z GPS, pro stanici, která stojí (Doma); *Tracker – pevný interval* –
  polohu z GPS každých N minut (od 1); nebo *Tracker – SmartBeaconing* podle toho, jak se pohybuješ (**Pohybuji se**:
  pěšky, na kole, autem) – vstoje zřídka, při rychlé jízdě častěji, v zatáčce hned. Přepnutím na profil se tracker
  spustí nebo zastaví podle této volby; tlačítkem polohy v horní liště ho mezitím dál spouštíš a zastavuješ (když
  tracker běží, maják čeká).
- **Moje poloha z**: *Pevná* – její **zeměpisná šířka a délka** ve stupních, nebo *Vybrat na mapě* (také: pravé
  tlačítko na mapě › Nastavit jako moji polohu, pro aktivní profil) – nebo *GPS*: ta nastavená v *Nastavení › Moje
  poloha* (bez fixu pevná poloha, pokud ji profil má).
- **Formát polohy**: *Obyčejný* (přečte ho každý program), *Komprimovaný* (kratší a přesný asi na 1 m, včetně kurzu
  a rychlosti; méně přesná poloha z nastavení soukromí jde obyčejně) nebo *Mic-E*: poloha v nejkratším paketu (kratší
  vysílání) se **stavem Mic-E** (Mimo službu, Na cestě, Ve službě, Na zpáteční cestě, Zaneprázdněn, Zvláštní,
  Přednostní) – třeba *Ve službě* pro jeden profil a *Zaneprázdněn* pro jiný při zajišťování akce.
- **Nastavit jako aktivní** na něj hned přepne: nastavení se uloží s ním jako aktivním (i s ostatním, co se ve
  formuláři změnilo). **Odebrat** ho smaže po **Uložit** (vždy zůstane aspoň jeden).

Aktivní profil je označený *Aktivní profil*. Hned přepne i klepnutí na značku v horní liště. Od té chvíle vše (poloha, zprávy, terminál, chat) odchází pod jeho SSID. Zprávy, konverzace a slyšené stanice
zůstávají, jak byly.

**Mic-E NOUZE** (pod profily) je jedna pro všechny: nejdřív se zeptá, pak jde s každou polohou, vždy jako Mic-E
a přesně, a zůstane zapnutá i po přepnutí profilu, dokud ji neukončíš – tady, nebo červeným štítkem v horní liště.

## Nastavení › Moje poloha

Jestli má poloha pevná, nebo z GPS, a jak ji posílá, si volí každý profil (*Nastavení › Stanice*). Tady GPS – jedna
pro všechny profily, které ji používají:

- Na telefonu **GPS telefonu**: aplikace se poprvé zeptá na povolení polohy.
- Na počítači **Moje GPS**: **USB GPS modul** (NMEA; jeho port a rychlost – *Automaticky* ji zjistí sama; tlačítko
  obnovit znovu hledá porty), nebo **gpsd** (Linux, Raspberry Pi, Mac s Homebrew): služba, která už GPS obsluhuje
  a sdílí ho, na tomto počítači na portu 2947 – nebo adresa jiného počítače, když jeho gpsd poslouchá v síti
  (`gpsd -G`).

Když aktivní profil používá GPS, tučně se ukáže, kde podle něj jsi. S fixem používá mapa i maják polohu z GPS (i její
výšku).

**Soukromí polohy**: jak přesně posílat polohu: přesně, nebo asi 200 m, 2 km, 20 km, 110 km (ostatní uvidí jen
čtverec). **Posílat rychlost a směr**, **Posílat nadmořskou výšku**. NOUZE jde vždy přesně.

## Nastavení › Tracker

Vlastní nastavení trackeru (jak často a jak posílá, má každý profil v Nastavení › Stanice):

- **Když stojím, jednou za**: jak často jde poloha, když se nehýbeš.
- **Přesnější (GPS pořád)** (iPhone, iPad): vypnuto, GPS telefonu odpočívá, když stojíš a mezi majáky v pevném
  intervalu – poloha je pak z Wi-Fi a mobilní sítě, asi na 100 m – a zapne se krátce před každým majákem a se
  SmartBeaconingem hned, jak se rozjedeš. Odpočívá také, když nejde nic odeslat (vysílání vypnuté a žádný maják
  na APRS-IS). Odpočívá jen, dokud je aplikace na obrazovce: mimo obrazovku iOS nedovolí GPS znovu zapnout, takže
  když aplikace z obrazovky odejde, převezme to GPS až do jejího otevření. Ušetří velkou část baterie; zapnuto,
  GPS běží celou dobu, co tracker. V obou případech první poloha
  po spuštění trackeru čeká až 30 sekund na polohu z GPS (asi na 50 m).
- **Nabídnout tracker, když to vypadá, že jedu** (telefon; potřebuje běh na pozadí).
- **Nabídnout vypnutí trackeru, když hodinu a půl stojím**.

Upozornění na výstrahy a stanice před tebou jsou v Nastavení › Upozornění.

## Nastavení › Připojení k TNC

- **Používat TNC**: po zapnutí jde nastavení TNC upravit a **Uložit a připojit** (nebo Uložit) ho připojí; vypnutím se
  hned odpojí (třeba jen APRS-IS), nastavení se přitom neztratí. Pod přepínačem je **stav** (připojeno, připojuji…
  s důvodem, vypnuto); s připojeným TNC tlačítko zní **Uložit a připojit znovu**, pro změněné nastavení. *Naladit* jde jen s připojeným TNC.
- **Podrobnosti spojení**: spojení v řádcích ke zkopírování do hlášení chyby – co to je (port, rychlost, Bluetooth),
  jak dlouho trvá, kolik bajtů a KISS rámců přišlo a kdy naposledy, poslední chyba a další pokus. Zapíšou se i do
  app.log (*O aplikaci › Kopírovat log*). Na Androidu s klasickým Bluetooth TNC navíc to, co telefon o zařízení ví
  (párování, typ, služby), a **Prohledat kanály**: zkusí se každý sériový Bluetooth kanál rádia a jen se poslouchá –
  nic se neodesílá –, spojení s TNC se mezitím přeruší; kanál, který se otevře a přinese bajty, bývá KISS TNC.
- **KISS přes TCP**: Direwolf, síťový most, Wi-Fi TNC – adresa a port. Na počítači tlačítko **Data2G (KV)** vyplní
  127.0.0.1:8100 a **VARA FM (KISS)** vyplní port KISS programu VARA FM (APRS a packet chat přes VARA FM).
- **Sériový port (USB)**: vyber port a rychlost; *Hledat sériové porty* obnoví seznam. Na Windows smí port mít
  otevřený jen jeden program – zavři jiné programy, které ho používají. U portu, který vypadá jako rádio Icom, se
  předvyplní 38400 Bd (říká to poznámka) – když nic nepřichází, zkus jinou rychlost.
- **Raspberry Pi** (sériové nebo USB TNC): **Obnovit TNC po výpadku USB** – 30 s poté, co TNC z USB zmizí (VF v kabelu,
  často po vysílání), se resetují řadiče USB; když ani o minutu později není zpátky, Pi se restartuje (nejvýš jednou za
  30 minut a jen když TNC od startu fungovalo). **Restartovat Raspberry Pi teď** ho restartuje odkudkoli přes web, po
  dotazu.
- **Síťový KISS server** (počítač a Raspberry Pi): jiné programy – YAAC, Xastir, APRSIS32, Pat – používají toto TNC
  přes síť jako KISS port Direwolfu (TCP, výchozí port 8001; pustí se jen programy z místní sítě). *Zapnuto – jen
  přijaté rámce*: každý rámec, který rádio uslyší, dostanou, co pošlou, se zahodí a aplikace běží dál jako obvykle.
  *Jen KISS TNC server*: programy přes něj přijímají i vysílají (vypínač TX platí dál) a aplikace nedělá nic jiného –
  žádné APRS, APRS-IS, maják, digipeater; obrazovka i displej Pi ukazují jen **KISS TNC SERVER** s připojenými
  programy a rámci, které prošly, dokud se nepřepne zpět.
- **TNC na USB (OTG kabel)** na telefonu, **Bluetooth** (spárované TNC, sériový profil) a **Bluetooth LE** (KISS přes
  BLE, najde se hledáním; ukážou se jen zařízení, která vypadají jako TNC – *Ukázat všechna zařízení* přidá hodinky,
  sluchátka, telefony). Také **LoRa APRS trackery** s firmwarem CA2RXU a jiná zařízení s Nordic UART (BLE) – v režimu
  KISS i textovém (TNC2), aplikace to pozná sama.
- **Zvukový modem (Direwolf)** na počítači: zvuková karta a PTT (VOX, CM108, sériový port); aplikace Direwolf nastaví a
  spustí. *Log Direwolfu* ukáže jeho výstup.
- **Starší TNC** (sériový port): TNC od MFJ, AEA nebo Kantronics, které se zapne v příkazovém režimu, aplikace při každém připojení přepne do KISS – vyber ho, nebo napiš jeho příkazy; *Při odpojení ukončit režim KISS* ho vrátí do příkazového režimu.
- **TX delay** pro TNC; **Po každém startu zapnout vysílání** (digipeater nebo iGate bez obsluhy).
- **Persistence** a **Slot time**: jak TNC sdílí obsazený kanál (často 63 a 100 ms); 0 nechá hodnoty TNC.
  TNC vestavěná v některých rádiích je ignorují.
- **Čekání před odpovědí ve spojení (T2)**: uzel často pošle několik rámců za sebou; terminál odpoví (a pošle, co jsi
  napsal) až tehdy, když tak dlouho žádný nepřijde, takže nevysílá do série rámců uzlu. Automaticky (0) čeká tak
  dlouho, jak trvá další rámec stejné délky při 1200 Bd, 1–3 s.
  Pokud spravuješ uzel: při 1200 Bd a dlouhých rámcích musí být jeho **FRACK** (jak dlouho čeká na naši odpověď) delší
  než vysílání celého jeho okna i s naší odpovědí – tři rámce po 236 bajtech trvají 5–6 s. S kratším uzel vyzve nebo
  pošle znovu dřív, než naše potvrzení stihne dorazit; pomůže MAXFRAME 2 nebo FRACK 10–12 s.
- **Cesta přes digipeatery**, se kterou pakety odcházejí (např. WIDE1-1,WIDE2-1): vyber obvyklou ze seznamu v poli
  (tlačítko na jeho konci; jsou tam i cesty, které jsi napsal dřív), nebo napiš vlastní.
- **Frekvence rádia**: rádia VR-N76, UV-PRO, GA-5WB se naladí z aplikace (*Naladit*, *Původní*). Jiná rádia (Kenwood TH-D74/D75, Yaesu…) příkaz v režimu KISS ignorují, i když aplikace hlásí, že ho odeslala.

## Nastavení › APRS-IS

Internetová síť APRS. **Připojit se k APRS-IS**: zapnutí vyžaduje jednou opsat větu o licenci.

- **Posílat i přes internet**: tvoje poloha (teď, pravidelně, tracker) a tvoje zprávy jdou na APRS-IS i rádiem.
- **Server** a **port** (např. euro.aprs2.net 14580), **passcode** (prázdné = spočítá se ze značky).
- **Přijímat pakety do** (km nebo mi od tvé polohy, 0 = žádné).
- **iGate: posílat pakety slyšené rádiem do APRS-IS** a **iGate: zprávy z internetu pro místní stanice vysílat
  rádiem** (jen se zapnutým vysíláním).

Pod tím stav; kontrolka *IS* svítí, když je spojení ověřené.

**Vlastní filtr APRS-IS** (pro pokročilé): místo okruhu příjmu se serveru pošle celý filtr tak, jak ho napíšeš, třeba
`m/100 p/OK t/n -p/CW` (100 km kolem tvé polohy, značky začínající OK, objekty NWS, bez předpony CW). Hodí se pro
speciální servery (např. firenet.aprs2.net). Každý server si pamatuje svůj filtr: po změně serveru se do pole vrátí
filtr, který jsi pro něj zadal dřív. Prázdné pole = okruh příjmu jako dosud. Popis filtrů: aprs-is.net › Filtry.

**Skrýt neověřené stanice (bez hesla, např. meteostanice CWOP)** (výchozí vypnuto): stanice přihlášené k APRS-IS
bez hesla, což APRS-IS v cestě označí (`TCPXX*` nebo `qAX`, třeba `TCPXX*,qAX,CWOP-4`). Servery APRS-IS takové pakety
dál nepouštějí, servery CWOP ano, takže skoro všechno jsou meteostanice programu Citizen Weather Observer Program,
ne radioamatérské. Meteostanice radioamatéra poslaná do CWOP s heslem zůstane. Zaškrtnuté: mapa a seznam Stanice
je vynechají; server je posílá dál (do filtru se nic nepřidává) a výpis paketů je ukazuje dál. Stanici slyšenou
rádiem to nikdy neskryje.

## Nastavení › Digipeater

**Digipeater**: *Vypnutý*, **fill-in** (WIDE1-1 – správná volba pro domácí stanici) nebo **plný** (WIDEn-N, nejvýš
zvolený počet v poli **Nejvýš hopů** – jen po dohodě s místní sítí). **Aliasy**, na které také odpovídá (např. RELAY).
Přeposílá jen při zapnutém vysílání; i rámce adresované tvé značce; stejný paket nejvýš jednou za 30 s. **Zdržení
(viscous)** u fill-in (výchozí): digipeater počká 5 s, a když mezitím paket zopakuje velký digipeater, sám už ho
nevysílá – síť je klidnější.

**Telemetrie stanice**: pro digipeater nebo iGate. **Posílat telemetrii** *Vypnuto*, *Internetem* (nic nejde do
éteru), *Rádiem* nebo *Rádiem i internetem*, **Každých** 10–60 minut: pět čísel (přijato rádiem, přeposláno, rádio →
internet, internet → rádio, nejvzdálenější stanice slyšená napřímo v km) jako APRS telemetrie; rádiem jednou za pár
hodin i jejich názvy. Pod tím naposledy odeslaný řádek; aprs.fi z nich kreslí grafy (*Grafy na aprs.fi*).

## Nastavení › Zprávy

- **Přijímat příchozí packet spojení**: jiná stanice se k tvé značce může připojit packetem (spojení AX.25, jako
  k BBS nebo k uzlu) – třeba ze svého terminálu – a spojení se objeví v *Terminálu*, kde si spolu píšete; přes VARA FM
  také. Jen se zapnutým vysíláním. Vypnuto: spojení se odmítne. APRS zprávy se to netýká, ty chodí vždy. Příjem
  souborů má vlastní volbu na obrazovce *Soubory* (a zapne příchozí spojení sám).
- **Odpovídat na dotazy APRS** (?APRS?, ?APRSP, ?APRSS …): aplikace odpoví sama; rádiem jen se zapnutým vysíláním.
  Na ?APRSV pošle název a verzi aplikace; na ?WX? odpoví, když je některý tvůj objekt meteostanice
  (soubor WXNOW.TXT): jeho počasí, čerstvě načtené, odejde rádiem.
- **Posílat zprávy bez diakritiky**: pro rádia, která ukážou jen obyčejná písmena – „Děkuji“ odejde jako „Dekuji“.
- **Číslovat zprávy a čekat na potvrzení** (zapnuté od začátku): vypnuté – každá zpráva odejde jednou, bez čísla
  ({01}), a nikdo ji nepotvrdí. Pro starší rádia a služby, které si s čísly zpráv neporadí.
- **Opakování zpráv**: rozestupy v sekundách mezi pokusy, dokud zprávu nikdo nepotvrdí, např. 30, 60, 120, 240 (1–10
  čekání od 10 s do 1 h).
- **Heslo Winlink** pro bránu WLNK-1: při každém přihlášení jdou do éteru jen tři jeho znaky.

**Skupiny zpráv** (APRS 1.2, kapitola 14): adresáti, jejichž zprávy se čtou vedle zpráv pro tvou značku, oddělené
čárkami, např. *ALL, QST, CQ*. Ve výchozím stavu žádné: přes internet by chodily z celého světa. Každá skupina má ve Zprávách vlastní konverzaci, nad každou zprávou její
odesílatel. Zpráva pro skupinu se nikdy nepotvrzuje – potvrzuje se jen zpráva pro tvou vlastní značku – a zpráva, kterou
skupině pošleš, jde jednou, bez čísla zprávy. Rádiem přicházejí z toho, co tvé rádio slyší. Přes internet si o ně aplikace neříká:
`g/ALL` by přineslo každou zprávu pro ALL na celém světě a nedá se omezit na tvůj kraj. Kdo je přesto chce, napíše si
v *Nastavení › APRS-IS* filtr, který si o ně řekne, např. svou oblast a `g/ALL/QST/CQ`. Bulletiny (BLN…) a výstrahy počasí
(NWS…) mají vlastní nástěnku a skupinami tu nejsou.

**Šablony zpráv**: vlastní připravené texty pro každé pole, kde se píše zpráva (zprávy, chat, terminál, bulletiny,
APRS OTA, GeoChat, Winlink, objekty), *Spravovat šablony…*. Tlačítko s textem vedle pole jednu vloží; samo se nic
neodešle.

## Nastavení › Historie zpráv

S vlastním **API klíčem aprs.fi** (zdarma, je v tvém účtu na aprs.fi) se konverzace doplní z aprs.fi: o zprávy, které
přišly, když bylo toto zařízení vypnuté, a o ty z tvých dalších zařízení. Na každém zadej stejný klíč a vypiš jejich
značky (např. N0CALL-7 N0CALL-10; používaná a ta bez SSID jsou zahrnuté). Aplikace se aprs.fi ptá po startu a když se
díváš na Zprávy, nejvýš jednou za 10 minut, a na *⋮ › Stáhnout zprávy z aprs.fi* (s otevřenou konverzací i na tvé
zprávy v ní). Stažené zprávy jsou označené *aprs.fi*; nic se nepotvrzuje ani nevysílá. Omezení: aprs.fi má jen to, co
se dostalo na internet; jeden dotaz vrací posledních 10 zpráv, takže po dlouhé nepřítomnosti nemusí být doplněno vše;
zprávy napsané na jiném zařízení se najdou jen u stanic, se kterými sis v poslední době psal; nemají stav doručení.

*Získat klíč: tvůj účet na aprs.fi* otevře stránku, kde klíč najdeš.

## Nastavení › Online deníky

Pro tlačítka **Nahrát** v deníku APRS OTA: tvoje spojení se nahrají do online deníků.

- **API klíč deníku QRZ**: najdeš ho v nastavení svého deníku na QRZ (API potřebuje předplatné QRZ).
- **Uživatel eQSL** (prázdné = tvoje značka), **Heslo eQSL** a **Přezdívka QTH v eQSL** jen tehdy, když máš na eQSL
  víc QTH.

Klíč i heslo zůstávají v tomto zařízení (a v jeho zálohách).

## Nastavení › TAK

Pro režim TAK (obrazovka TAK, TAK přes rádio):

- **Volací znak v TAK** (prázdné = tvoje značka), **tým** (barva) a **role**.
- **Posílat moji polohu každých** N minut (0 = jen tlačítkem).
- **Také ATAK s pluginem UV-CORE** (BTECH UV-PRO): čtou a ukazují se i jeho polohy a chat.

**TAK v síti (ATAK, WinTAK, iTAK)** – funguje i bez režimu TAK, do éteru nic nejde:

- **Posílat slyšené APRS stanice do TAK**: jako CoT klientům TAK v místní síti (multicast 239.2.3.1:6969 – slyší ho bez
  nastavování); **Jen ty slyšené rádiem**; **Kam** (adresa:port, prázdné = obvyklé místo).
- **Ukazovat uživatele TAK ze sítě na mapě**.
- **Kreslit stanice našimi ikonami APRS**: nejdřív *Uložit balíček ikon pro TAK* a ZIP naimportuj do ATAK (Import ›
  Local SD) nebo ho přetáhni na mapu WinTAK.

## Nastavení › VARA · Data2G

Jen na počítači. **Adresa** a **port** modemu VARA FM nebo Data2G pro spojení v Terminálu a soubory (prázdná adresa =
vypnuto). VARA FM běží samostatně (Windows, nebo Wine na Linuxu) s rádiem na zvukové kartě. *Vyplnit pro Data2G*
nastaví 127.0.0.1:8300; *Návod k Data2G* otevře DATA2G.md. Packet chat a APRS přes VARA FM jdou naopak přes jeho port
KISS: Nastavení › Připojení k TNC › *VARA FM (KISS)*.

## Nastavení › BBS SERVER

SSID BBS a tlačítko *Nastavení BBS*, které otevře karty na obrazovce BBS SERVER (nastavení, uživatelé, soubory).

## Nastavení › Offline mapy

Import vlastních map pro provoz bez internetu (*Importovat mapu…*): rastrové **MBTiles, PMTiles, SQLiteDB** (OsmAnd,
Locus), ZIP s dlaždicemi z/x/y nebo ZIP/7z s takovými soubory (7z na počítači se 7-Zipem) a mapy **APRSdos** (*.MAP).
Vektorové mapy podporované nejsou. Vybírají se tlačítkem zdroje mapy; kde importovaná mapa dlaždice nemá, ukáže se
základní mapa.

Seznam ukazuje každou mapu a co pokrývá; šipky ji posunou výš nebo níž, koš ji odebere. **Nejpodrobnější mapa
nahoře**: kde se mapy překrývají, ukáže se ta nejpodrobnější (vypnuto: nahoře je první v seznamu). **Vzhled APRSdos**:
černé pozadí a pod mapami APRSdos nic dalšího.

## Nastavení › Trasy a značky

Soubory GPX, KML a KMZ nahrané tady nebo v okně mapy *Trasy (GPX, KML)…*, ukázané stejně jako tam: každý s okem,
svými trasami a Body trasy, barvami, *Sledovat* a *Ukázat na mapě*. **Soubor přetáhni za úchyt** (⋮⋮ vlevo) na jiné
místo: okno Trasy je ukazuje v tomto pořadí. **Nahrát** přidá další. Jsou to soubory, ne nastavení: změna platí
hned, bez *Uložit*.

## Nastavení › Výstrahy počasí

**Používat výstrahy americké meteorologické služby (NWS)**: výstrahy NWS (NWS-WARN, NWS-WATCH, NWS-ADVIS…) jmenují
okresy a zóny, kterých se týkají. Zapnuto: obrazovka Bulletiny je posuzuje podle vzdálenosti těch oblastí, mapa je
kreslí (*Výstrahy počasí (oblasti)* v menu mapy) a zrušení je ukončí. Vypnuto: jsou to obyčejné bulletiny. Obrysy
oblastí jsou součástí aplikace; čerstvá kopie se stahuje jednou za měsíc, když výstrahy chodí (řádek pod tím říká,
kolik oblastí zná).

**Výplň oblastí výstrah na mapě** (0–60 %), projeví se hned. **Smazat všechny výstrahy počasí** je odebere z nástěnky
i z mapy, po dotazu.

## Nastavení › API pro jiné programy

Počítač a Raspberry Pi. REST API (JSON) pro jiné programy: zakládat, měnit, zapínat a mazat tvé APRS objekty; číst stav,
slyšené stanice, rámce z éteru a stanice vysílající EMERGENCY (a potvrzovat je). **Povolit API**; **Povolit i z jiných
počítačů v síti** (jinak jen z tohoto počítače) a jeho **port** (8765); **Také posílat zprávy a dotazy** (POST /send,
nejvýš 10 za 10 minut). Potřebuje **klíč** (*Kopírovat klíč*, *Nový klíč* – starý přestane platit). Pod tím adresa a
jestli běží. *Jak ho použít (API.md)*.

## Nastavení › Vzhled

Motiv (světlý / tmavý / podle systému) a menu schované za ☰.

**Barvy**: čtyři schémata – Šalvěj (jemná zelená, výchozí), Břidlice (tlumená modrá), Písek (teplá béžová)
a Klasická (indigo). Vzhled i barvy se po výběru hned ukážou, ale zůstanou jen po *Uložit*; při odchodu z Nastavení
bez uložení se aplikace zeptá a *Zahodit* vrátí uložený vzhled.

**Jak mapa kreslí stanice** (zůstane po *Uložit*, mapa to hned ukáže):

- **Ikony APRS (aprs.fi)**: standardní symboly aprs.fi; vypnuté, dřívější emoji na bílém kolečku.
- **Barevné štítky**: barva štítku říká, jak byla stanice slyšet (zelená rádiem, bílá z internetu, tvoje vlastní
  červená, sledovaná značka modrá); vypnuté, všechny štítky jsou bílé.
- **Rozestavit překrývající se stanice**: při přiblížení se ikony, které by se překrývaly, rozestoupí a šedá čára vede
  tam, kde stanice opravdu je.
- **Štítky stanic**: co je na štítku pod značkou, pro všechny stanice stejně – rychlost a směr, výška, počasí, před
  jakou dobou byla slyšet – a *Šipka směru u stanice v pohybu*.

## Nastavení › Upozornění

**Značky zvýrazněné na mapě** a **upozornění na ně**: když se některá ozve po hodině ticha, když bude blíž než zvolená
vzdálenost, nebo když ji slyšíš napřímo bez digipeateru – bublina se zvukem, a když aplikace není vepředu, systémové
oznámení. Značka bez SSID platí pro všechna její SSID.

**Když zmlkne**: zvýrazněná značka slyšená od spuštění aplikace, která se pak neozve po zvolenou dobu (10 minut až
2 hodiny) – upozorní jednou a znovu, až se zase ozve. Pro vlastní trackery a digipeatery nebo net, kde všichni
vysílají polohu.

**Stanice vysílá EMERGENCY** (zapnuté od začátku): když kterákoli stanice vyšle Mic-E EMERGENCY, zazní siréna a nad
každou obrazovkou zůstane **červený pruh** – kdo, jak daleko a kterým směrem, od kdy – s tlačítky *Ukázat* (na mapě)
a *Potvrdit*. Zmizí po potvrzení, nebo když stanice pošle jiný druh polohy; na mapě zůstává stanice v tísni
červená. Na Raspberry Pi to má i API (`GET /status`, `emergencies`), pro displej vedle rádia.

**Upozorňovat na výstrahy před sebou** (nehody, uzavírky, požáry, povodně… ve výseči před tebou) a **Upozorňovat na jiné
jedoucí stanice před sebou** (doháníš ji, nebo jede proti tobě), když běží tracker; **Dívat se dopředu**:
jak daleko.

**Zvuky**: pípnutí při vysílání, nová zpráva APRS, potvrzení mé zprávy protistanicí, packet chat, TAK GeoChat,
výstraha před tebou a jedoucí stanice před tebou – každý zvlášť, *Přehrát* je pustí. Siréna EMERGENCY patří
k volbě *Stanice vysílá EMERGENCY* výše.

## Nastavení › Záloha a obnova

Jeden zip se vším, co si aplikace pamatuje (nastavení a profily, zprávy a historie, trasy, Winlink, BBS; bez offline
map). Obsahuje i passcode a hesla, takže ho ulož na bezpečné místo. **Na počítači**: *Uložit zálohu…* do zvoleného
souboru, a když zaškrtneš *Zálohovat jednou denně, dokud aplikace běží*, aplikace sama ukládá zálohu do vybrané
složky (třeba do cloudu nebo na NAS) a nechá nejnovější (*Nechat nejnovějších*, 0 = všechny); vedle *Zálohovat teď*
a *Otevřít složku*, pod tím kdy vznikla poslední. **Na telefonu**: *Stáhnout zálohu* nabídne zip k uložení (Stažené,
cloudový disk). *Obnovit ze zálohy…* zálohu zkontroluje, zeptá se a aplikaci spustí znovu už s daty ze zálohy; to,
co nahradila, zůstane v before-restore.zip ve složce s daty. Zálohu z počítače jde obnovit i v telefonu a naopak.

**Vše smazat a začít znovu** (úplně dole) smaže všechna nastavení, profily, zprávy a historii a aplikace začne jako
nová: jazyk, upozornění a průvodce. Upozorní, o co přijdeš, a než něco smaže, chce napsat slovo (SMAZAT); pokud to
můžeš chtít zpět, ulož si nejdřív zálohu. Offline mapy zůstanou a smazaná data se ještě jednou uloží do
before-restore.zip ve složce s daty. Na serveru stanice není (používají ho i další).

## Místo na disku

Co aplikace zapisuje sama, má meze: logy terminálu (180 dní, nejvýš 100 MB), log BBS (při 1 MB se otočí), zaznamenaná
trasa (týden, nejvýš 50 000 bodů), přijaté soubory (odmítnou se, když by se nevešly), denní zálohy (nikdy bez konce).
Když na disku zbývá méně než 300 MB, všechno to se pozastaví, stanice dál běží a aplikace na to upozorní – důležité pro
bezobslužné stanice na starém PC nebo na Raspberry Pi.

## Řešení potíží

- **TNC nesvítí zeleně**: zkontroluj port a rychlost, kabel, zda TNC běží v režimu KISS. Na Windows smí COM port
  mít otevřený jen jeden program (zavři např. HT Commander); u Bluetooth použij **odchozí** COM port, nebo rovnou
  Bluetooth LE.
- **TNC svítí, pakety odcházejí, ale rádio nikdy nevysílá**: aplikace paket předá TNC; jestli rádio začne vysílat,
  je věc rádia a aplikace to nevidí. U rádií s vestavěným TNC (Icom, Kenwood, Yaesu…) se KISS přes Bluetooth nebo
  USB obvykle musí nastavit v menu rádia – jeho datový nebo KISS režim, pásmo či kanál, na kterém vysílá – viz návod
  k rádiu. Že paket odešel, potvrdí digipeater, který tě zopakuje, nebo aprs.fi, kde se paket objeví.
- **TNC svítí, ale nic nepřichází**: rádio na správném kmitočtu (144.800 v Evropě, 144.390 v Severní Americe), otevřený squelch, hlasitost
  a nastavení KISS v rádiu.
- **IS „neověřeno“**: špatný passcode – nech pole prázdné, spočítá se ze značky.
- **Antivirus hlásí instalátor**: program není podepsaný certifikátem; je to falešný poplach, zdrojový kód je veřejný.
- **Něco se zaseklo**: *O aplikaci › Zkopírovat protokol* a pošli ho autorovi (GitHub issues).
