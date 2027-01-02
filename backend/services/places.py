"""Where a headline is: the place it names, found in a list of countries, cities, straits and oil sites (1.58.0). Nothing is guessed: no named place, no pin.

Names and positions come from GeoNames (CC BY 4.0) and Natural Earth, plus straits, seas and oil sites written by hand. Each line: name|latitude|longitude|kind;
kind 1 is a whole country, state or sea (the globe marks it as an area, never as an exact spot), 2 a city, 3 one exact site, 0 a word
like Israeli or US that often names who did it, used only when nothing better is there (the country follows)."""
from __future__ import annotations
import re

_RAW = """\
Abadan|30.339|48.304|2
Abakan|53.715|91.426|2
Abeokuta|7.156|3.345|2
Abidjan|5.354|-4.002|2
Abobo|5.416|-4.016|2
Abqaiq|25.94|49.67|3
Abu Dhabi|24.451|54.397|2
Abuja|9.058|7.495|2
Abū Ghurayb|33.306|44.185|2
Abū al-Kahṣīb|30.443|47.878|2
Accra|5.556|-0.197|2
Adamstown|-25.066|-130.101|2
Adana|36.986|35.325|2
Addis Ababa|9.025|38.747|2
Adelaide|-34.929|138.599|2
Aden|12.78|45.039|2
Admiralteisky|59.923|30.3|2
Afghan|33.82|65.93|0|Afghanistan
Afghanistan|33.82|65.93|1
Agra|27.183|78.017|2
Aguascalientes|21.883|-102.284|2
Ahmedabad|23.026|72.587|2
Ahvaz|31.319|48.684|2
Aihara|35.6|139.317|2
Akure|7.253|5.193|2
Al Ain City|24.192|55.761|2
Al Başrah al Qadīmah|30.503|47.815|2
Al Diwaniyah|31.993|44.926|2
Al Fallūjah|33.349|43.786|2
Al Hillah|32.464|44.42|2
Al Madīnah|30.963|47.27|2
Al Mawşil al Jadīdah|36.333|43.106|2
Al Maḩmūdīyah|33.062|44.366|2
Al Miqdādīyah|33.979|44.937|2
Al Qāmishlī|37.052|41.231|2
Al Ḩasakah|36.502|40.748|2
Al Ḩudaydah|14.798|42.955|2
Al ‘Amārah|31.836|47.145|2
Al-Kut|32.513|45.818|2
Aland Islands|60.23|19.94|1
Alaska|64.5|-152.5|1
Albania|41.13|20.05|1
Albuquerque|35.084|-106.651|2
Aleppo|36.201|37.161|2
Alexandria|31.202|29.916|2
Algeria|28.06|2.63|1
Algerian|28.06|2.63|0|Algeria
Algiers|36.732|3.087|2
Almaty|43.252|76.912|2
Alofi|-19.053|-169.92|2
Alīgarh|27.881|78.075|2
America|39.89|-98.82|1
American|39.89|-98.82|0|United States
American Samoa|-14.3|-170.72|1
Amman|31.955|35.945|2
Amritsar|31.622|74.875|2
Amsterdam|52.374|4.89|2
Anaheim|33.835|-117.915|2
Anchorage|61.218|-149.9|2
Andijon|40.783|72.351|2
Andorra|42.54|1.56|1
Andorra la Vella|42.508|1.521|2
Angarsk|52.56|103.914|2
Angola|-12.31|17.56|1
Anguilla|18.22|-63.07|1
Ankang|32.68|109.017|2
Ankara|39.92|32.854|2
Anqing|30.514|117.047|2
Anshan|41.124|122.99|2
Anshun|26.25|105.933|2
Antalya|36.908|30.696|2
Antananarivo|-18.914|47.536|2
Antarctica|-84.68|83.04|1
Antigua and Barbuda|17.08|-61.79|1
Antipolo|14.626|121.123|2
Anyang|36.096|114.383|2
Apia|-13.833|-171.767|2
Ar Raqqah|35.953|39.008|2
Arabian Sea|16.0|64.0|1
Aramco|26.3|50.14|3
Ardabīl|38.25|48.293|2
Arequipa|-16.399|-71.537|2
Argentina|-34.54|-64.75|1
Argentine|-34.54|-64.75|0|Argentina
Arifwala|30.291|73.066|2
Arizona|34.3|-111.7|1
Arkhangel’sk|64.546|40.552|2
Armavir|44.998|41.115|2
Armenia|40.29|44.94|1
Armenian|40.29|44.94|0|Armenia
Aruba|12.52|-69.98|1
Arāk|34.095|49.698|2
As Samawah|31.332|45.294|2
Ash Sharqāt|35.517|43.228|2
Ash Shaţrah|31.409|46.173|2
Ashdod|31.792|34.65|2
Ashgabat|37.95|58.383|2
Asmara|15.338|38.932|2
Astana|51.18|71.446|2
Astrakhan|46.35|48.041|2
Asunción|-25.286|-57.647|2
Athens|37.984|23.728|2
Atlanta|33.749|-84.388|2
Auckland|-36.849|174.763|2
Aurangabad|19.878|75.342|2
Austin|30.267|-97.743|2
Australia|-12.43|123.58|1
Australian|-12.43|123.58|0|Australia
Austria|47.59|14.11|1
Avarua|-21.207|-159.775|2
Avtozavodskyi|49.098|33.432|2
Azerbaijan|40.34|47.67|1
Azerbaijani|40.34|47.67|0|Azerbaijan
Bab el-Mandeb|12.6|43.35|3
Bade|24.93|121.284|2
Baghdad|33.341|44.401|2
Bahamas|24.7|-78.04|1
Bahawalpur|29.398|71.675|2
Bahrain|26.04|50.54|1
Bakersfield|35.373|-119.019|2
Baku|40.378|49.892|2
Balakovo|52.026|47.797|2
Balashikha|55.795|37.948|2
Baltic Sea|57.5|19.5|1
Baltimore|39.29|-76.612|2
Bamako|12.609|-7.975|2
Bandar Abbas|27.18|56.27|3
Bandar Lampung|-5.429|105.261|2
Bandar Seri Begawan|4.89|114.94|2
Bandar-e Māhshahr|30.557|49.189|2
Bandung|-6.922|107.607|2
Bangkok|13.754|100.501|2
Bangladesh|23.89|90.23|1
Bangui|4.361|18.555|2
Banjul|13.453|-16.578|2
Bank of England|51.514|-0.089|3
Bank of Japan|35.686|139.771|3
Bannu|32.985|70.604|2
Banqiao|25.014|121.467|2
Bao'an|22.552|113.883|2
Baoding|38.873|115.462|2
Baoji|34.368|107.237|2
Baoshan|31.408|121.49|2
Baotou|40.652|109.844|2
Baqubah|33.754|44.605|2
Barbados|13.18|-59.56|1
Barcelona|41.389|2.159|2
Bareilly|28.367|79.432|2
Barnaul|53.362|83.728|2
Barquisimeto|10.065|-69.357|2
Barranquilla|10.969|-74.781|2
Basrah|30.509|47.78|2
Basse-Terre|15.997|-61.732|2
Basseterre|17.296|-62.725|2
Batam|1.149|104.025|2
Battagram|34.677|73.023|2
Bayan Nur|40.741|107.386|2
Bayjī|34.929|43.489|2
Bazhong|31.869|106.744|2
Bağcılar|41.039|28.857|2
Beersheba|31.252|34.791|2
Beijing|39.907|116.397|2
Beirut|33.893|35.502|2
Bekasi|-6.235|106.99|2
Belarus|53.52|28.02|1
Belgium|50.64|4.65|1
Belgorod|50.603|36.581|2
Belgrade|44.804|20.465|2
Belize|17.19|-88.72|1
Belmopan|17.254|-88.764|2
Belo Horizonte|-19.921|-43.938|2
Belém|-1.456|-48.504|2
Bengaluru|12.972|77.594|2
Bengbu|32.941|117.361|2
Benghazi|32.115|20.069|2
Benin|9.64|2.33|1
Benin City|6.338|5.626|2
Benxi|41.289|123.765|2
Berezniki|59.409|56.82|2
Berlin|52.524|13.411|2
Bermuda|32.31|-64.76|1
Bern|46.948|7.447|2
Bhayandar|19.302|72.851|2
Bhiwandi|19.3|73.059|2
Bhopal|23.255|77.403|2
Bhubaneswar|20.272|85.834|2
Bhutan|27.41|90.4|1
Bibirevo|55.883|37.6|2
Bijie|27.302|105.286|2
Bila Tserkva|49.799|30.116|2
Birmingham|52.481|-1.9|2
Bishkek|42.87|74.59|2
Bissau|11.864|-15.598|2
Biysk|52.534|85.197|2
Biên Hòa|10.945|106.824|2
Black Sea|43.3|34.0|1
Blagoveshchensk|50.276|127.526|2
Blantyre|-15.785|35.009|2
Bnei Brak|32.081|34.834|2
Bobo-Dioulasso|11.181|-4.295|2
Bogor|-6.594|106.789|2
Bogotá|4.61|-74.082|2
Bojnūrd|37.475|57.329|2
Bolivia|-16.68|-64.7|1
Borshchahivka|50.432|30.39|2
Borūjerd|33.897|48.752|2
Bosnia and Herzegovina|44.17|17.77|1
Bosphorus|41.1|29.07|3
Bosporus|41.1|29.07|3
Boston|42.358|-71.06|2
Botswana|-22.17|23.81|1
Bouaké|7.694|-5.03|2
Bozhou|33.877|115.77|2
Brasília|-15.78|-47.93|2
Bratislava|48.148|17.107|2
Bratsk|56.133|101.614|2
Brazil|-10.69|-53.24|1
Brazilian|-10.69|-53.24|0|Brazil
Brazzaville|-4.266|15.283|2
Bridgetown|13.107|-59.62|2
Brisbane|-27.468|153.028|2
Britain|53.83|-2.41|1
British|53.83|-2.41|0|United Kingdom
British Indian Ocean Territory|-7.33|72.45|1
British Virgin Islands|18.42|-64.62|1
Brooklyn|40.65|-73.95|2
Brunei|4.49|114.59|1
Brussels|50.85|4.35|3
Bryansk|53.271|34.321|2
Bucharest|44.432|26.106|2
Bucheon-si|37.499|126.783|2
Budapest|47.498|19.04|2
Budta|7.204|124.44|2
Buenos Aires|-34.613|-58.377|2
Buffalo|42.886|-78.878|2
Bujumbura|-3.382|29.361|2
Bukavu|-2.491|28.843|2
Bulgaria|42.77|25.21|1
Buraydah|26.326|43.975|2
Burkina Faso|12.27|-1.76|1
Burma|21.15|96.49|1
Bursa|40.196|29.06|2
Burundi|-3.36|29.88|1
Busan|35.102|129.03|2
Bushehr|28.97|50.84|3
Bābol|36.551|52.679|2
Bīrjand|32.866|59.221|2
Būkān|36.521|46.209|2
Cabo Verde|15.08|-23.64|1
Cagayan de Oro|8.482|124.647|2
Cairo|30.063|31.25|2
Calgary|51.05|-114.085|2
Cali|3.431|-76.52|2
California|37.2|-119.5|1
Callao|-12.052|-77.135|2
Caloocan|14.65|120.968|2
Camayenne|9.535|-13.688|2
Cambodia|12.72|104.91|1
Cameroon|5.68|12.73|1
Campinas|-22.906|-47.061|2
Campo Grande|-20.443|-54.646|2
Canada|58.59|-99|1
Canadian|58.59|-99|0|Canada
Canberra|-35.283|149.128|2
Cancún|21.174|-86.847|2
Cape Town|-33.926|18.423|2
Cape of Good Hope|-34.4|18.47|3
Capitol Hill|38.89|-77.009|3
Caracas|10.488|-66.879|2
Cartagena|10.398|-75.493|2
Casablanca|33.588|-7.611|2
Castries|13.996|-61.006|2
Cayenne|4.938|-52.335|2
Cayman Islands|19.32|-81.29|1
Cebu City|10.317|123.891|2
Central African Republic|6.57|20.46|1
Centralniy|59.931|30.361|2
Chad|15.28|18.64|1
Chandigarh|30.736|76.788|2
Chang-hua|24.073|120.563|2
Changchun|43.88|125.323|2
Changde|29.032|111.698|2
Changhua|24.069|120.551|2
Changsha|28.199|112.971|2
Changshu|31.646|120.742|2
Changwon|35.228|128.681|2
Changzhi|36.184|113.105|2
Changzhou|31.774|119.954|2
Chaozhou|23.654|116.623|2
Charlotte|35.227|-80.843|2
Charlotte Amalie|18.342|-64.931|2
Chattogram|22.338|91.832|2
Cheboksary|56.132|47.246|2
Chelyabinsk|55.161|61.429|2
Chengdu|30.667|104.067|2
Chennai|13.088|80.278|2
Chenzhou|25.8|113.033|2
Cheongju-si|36.637|127.49|2
Cherepovets|59.133|37.9|2
Cherkasy|49.445|32.057|2
Chernihiv|51.505|31.287|2
Chernivtsi|48.29|25.932|2
Chiayi City|23.479|120.449|2
Chiba|35.6|140.117|2
Chicago|41.85|-87.65|2
Chihuahua|28.635|-106.089|2
Chile|-34.36|-70.95|1
China|36.76|103.35|1
Chinese|36.76|103.35|0|China
Chisinau|47.009|28.859|2
Chita|52.043|113.492|2
Chongqing|29.56|106.558|2
Chula Vista|32.64|-117.084|2
Chuzhou|32.322|118.298|2
Cincinnati|39.127|-84.514|2
Ciudad Guayana|8.351|-62.641|2
Ciudad Juárez|31.72|-106.461|2
Ciudad Nezahualcoyotl|19.401|-99.015|2
Ciudad de la Paz|1.593|10.824|2
Cixi|30.176|121.246|2
Cleveland|41.499|-81.695|2
Cochabamba|-17.382|-66.16|2
Cockburn Town|21.461|-71.142|2
Coimbatore|11.006|76.966|2
Colombia|3.9|-73.08|1
Colombian|3.9|-73.08|0|Colombia
Colombo|6.935|79.849|2
Colorado|39.0|-105.5|1
Colorado Springs|38.834|-104.821|2
Columbus|39.961|-82.999|2
Comoros|-11.65|43.34|1
Conakry|9.538|-13.677|2
Congo|-2.87|23.64|1
Cook Islands|-21.22|-159.79|1
Copenhagen|55.676|12.566|2
Corpus Christi|27.801|-97.396|2
Costa Rica|9.98|-84.19|1
Crimea|45.3|34.4|1
Croatia|45.16|16.42|1
Cuba|21.63|-78.91|1
Cuban|21.63|-78.91|0|Cuba
Culiacán|24.802|-107.394|2
Curacao|12.2|-68.97|1
Curitiba|-25.428|-49.273|2
Cushing|35.985|-96.767|3
Cyprus|34.92|33.01|1
Czech Republic|49.74|15.32|1
Czechia|49.74|15.32|1
Córdoba|-31.406|-64.189|2
Cúcuta|7.907|-72.505|2
Cần Thơ|10.037|105.788|2
DRC|-2.87|23.64|1
Da Nang|16.068|108.221|2
Daegu|35.87|128.591|2
Daejeon|36.349|127.385|2
Dakar|14.694|-17.444|2
Dalian|38.912|121.602|2
Dallas|32.783|-96.807|2
Damascus|33.51|36.291|2
Dammam|26.434|50.103|2
Danish|56.23|9.35|0|Denmark
Danshui|25.172|121.443|2
Daqing|46.583|125.0|2
Dar es Salaam|-6.823|39.27|2
Darnytsya|50.416|30.695|2
Datong|40.094|113.291|2
Davao|7.073|125.613|2
Davos|46.8|9.83|3
Dazhou|31.211|107.463|2
Deir ez-Zor|35.336|40.141|2
Delhi|28.652|77.231|2
Democratic Republic of the Congo|-2.87|23.64|1
Denmark|56.23|9.35|1
Denver|39.739|-104.985|2
Depok|-6.4|106.819|2
Dera Ismail Khan|31.831|70.902|2
Desna|50.522|30.682|2
Desnyanskyi|51.506|31.317|2
Detroit|42.331|-83.046|2
Deyang|31.13|104.382|2
Dezful|32.381|48.406|2
Dhaka|23.71|90.407|2
Dhamār|14.543|44.405|2
Dhanbad|23.798|86.43|2
Dhārāvi|19.05|72.867|2
Dihok|36.866|42.988|2
Dili|-8.559|125.574|2
Diyarbakır|37.914|40.217|2
Djibouti|11.75|42.56|1
Dnipro|48.467|35.041|2
Dniprovskyi|50.454|30.601|2
Dodoma|-6.172|35.739|2
Doha|25.285|51.531|2
Dombivali|19.217|73.083|2
Dominica|15.44|-61.36|1
Dominican Republic|18.9|-70.51|1
Donbas|48.3|38.0|1
Donetsk|48.023|37.802|2
Dongguan|23.018|113.749|2
Dongying|37.463|118.492|2
Douala|4.048|9.704|2
Douglas|54.15|-4.483|2
Dubai|25.077|55.309|2
Dublin|53.333|-6.249|2
Duque de Caxias|-22.786|-43.312|2
Durban|-29.858|31.029|2
Durham|35.994|-78.899|2
Dushanbe|38.536|68.779|2
Dutch|52.28|5.63|0|The Netherlands
Dzerzhinsk|56.244|43.455|2
ECB|50.109|8.703|3
East Jerusalem|31.783|35.234|2
Ecatepec de Morelos|19.605|-99.061|2
Ecuador|-1.44|-78.39|1
Edmonton|53.55|-113.469|2
Egypt|26.46|29.88|1
Egyptian|26.46|29.88|0|Egypt
El Paso|31.759|-106.487|2
El Salvador|13.74|-88.87|1
Emirates|23.9|54.3|1
Emirati|23.9|54.3|0|United Arab Emirates
Engels|51.484|46.105|2
Enugu|6.441|7.499|2
Equatorial Guinea|1.57|10.47|1
Erbil|36.191|44.009|2
Eritrea|15.36|38.85|1
Erzurum|39.909|41.277|2
Esenyurt|41.027|28.677|2
Eskişehir|39.777|30.521|2
Eslamshahr|35.552|51.235|2
Estonia|58.68|25.84|1
Eswatini|-26.56|31.48|1
Ethiopia|8.61|39.61|1
Ethiopian|8.61|39.61|0|Ethiopia
Evaton|-26.533|27.85|2
Faisalabad|31.416|73.09|2
Falkland Islands|-51.74|-58.76|1
Fardīs|35.755|50.997|2
Faridabad|28.411|77.313|2
Faroe Islands|62.17|-6.88|1
Fed|38.893|-77.046|3
Federal Reserve|38.893|-77.046|3
Fengshan|22.627|120.361|2
Fengxiang|30.858|121.468|2
Fiji|-17.82|177.97|1
Filipino|15.95|121.42|0|Philippines
Finland|64.26|26.21|1
Finnish|64.26|26.21|0|Finland
Florida|28.3|-81.9|1
Flying Fish Cove|-10.422|105.679|2
Fordow|34.88|50.99|3
Fort Wayne|41.131|-85.129|2
Fort Worth|32.725|-97.321|2
Fort-de-France|14.604|-61.074|2
Fortaleza|-3.717|-38.543|2
Fortechnyi|48.499|32.254|2
Foshan|23.027|113.131|2
France|46.57|2.46|1
Freetown|8.487|-13.236|2
French|46.57|2.46|0|France
French Polynesia|-17.66|-149.42|1
French Southern Territories|-49.3|69.49|1
Fresno|36.748|-119.772|2
Fujairah|25.17|56.36|3
Fukuoka|33.6|130.417|2
Funafuti|-8.524|179.194|2
Fushun|41.887|123.944|2
Fuyang|32.9|115.817|2
Fuzhou|26.061|119.306|2
Gabon|-0.59|11.79|1
Gaborone|-24.655|25.909|2
Gambia|13.45|-15.4|1
Ganzhou|25.847|114.933|2
Gaza|31.42|34.36|1
Gaza Strip|31.42|34.36|1
Gaziantep|37.059|37.383|2
Gazipur|23.998|90.422|2
General Santos|6.113|125.172|2
George Town|19.287|-81.374|2
Georgetown|6.804|-58.155|2
German|51.03|10.35|0|Germany
Germany|51.03|10.35|1
Ghana|7.95|-1.22|1
Ghāziābād|28.665|77.439|2
Gibraltar|36.145|-5.353|2
Gitega|-3.427|29.925|2
Giza|30.009|31.209|2
Goiânia|-16.679|-49.254|2
Golan Heights|33.0|35.8|3
Golestān|35.518|51.182|2
Gol’yanovo|55.823|37.813|2
Gonbad-e Kāvūs|37.25|55.167|2
Gorakhpur|29.448|75.672|2
Gorgān|36.843|54.444|2
Goyang-si|37.656|126.835|2
Gqeberha|-33.961|25.615|2
Greece|39.46|22.57|1
Greek|39.46|22.57|0|Greece
Greenland|73.08|-41.8|1
Greensboro|36.073|-79.792|2
Grenada|12.12|-61.68|1
Grozny|43.312|45.689|2
Grytviken|-54.281|-36.509|2
Guadalajara|20.677|-103.347|2
Guam|13.44|144.77|1
Guangzhou|23.117|113.25|2
Guang’an|30.474|106.637|2
Guankou|28.159|113.627|2
Guarulhos|-23.463|-46.533|2
Guatemala|15.69|-90.37|1
Guatemala City|14.641|-90.513|2
Guayaquil|-2.196|-79.886|2
Guigang|23.116|109.595|2
Guilin|25.28|110.296|2
Guinea|10.44|-10.93|1
Guinea-Bissau|12.06|-14.92|1
Guiyang|26.583|106.717|2
Gujranwala|32.156|74.187|2
Gulf of Aden|12.3|47.5|1
Gulf of America|25.5|-90.0|1
Gulf of Mexico|25.5|-90.0|1
Gulf of Oman|24.8|58.3|1
Gurugram|28.46|77.026|2
Gustavia|17.896|-62.85|2
Gustavo Adolfo Madero|19.494|-99.111|2
Guwahati|26.184|91.746|2
Guyana|4.79|-58.98|1
Gwalior|26.23|78.173|2
Gwangju|35.155|126.916|2
Haifa|32.813|34.999|2
Haikou|20.034|110.347|2
Haiphong|20.865|106.683|2
Haiti|18.93|-72.68|1
Hamadān|34.799|48.515|2
Hamamatsu|34.7|137.733|2
Hamburg|53.551|9.993|2
Hamilton|32.295|-64.783|2
Handan|36.61|114.488|2
Hangzhou|30.294|120.161|2
Hanoi|21.024|105.841|2
Hanzhong|33.075|107.022|2
Harare|-17.828|31.053|2
Harbin|45.75|126.65|2
Havana|23.133|-82.383|2
Hawaii|20.8|-156.9|1
Heard Island and McDonald Islands|-53.09|73.52|1
Hebron|31.529|35.094|2
Hefei|31.864|117.281|2
Hegang|47.347|130.29|2
Helsinki|60.17|24.935|2
Henderson|36.04|-114.982|2
Hengyang|26.889|112.619|2
Hermosillo|29.089|-110.967|2
Heshan|28.569|112.347|2
Heze|35.239|115.474|2
Hezhou|24.404|111.567|2
Hiroshima|34.4|132.45|2
Ho Chi Minh City|10.823|106.63|2
Hodeidah|14.8|42.95|3
Hohhot|40.811|111.652|2
Homs|34.724|36.726|2
Honduras|14.83|-86.62|1
Hong Kong|22.32|114.17|3
Hong Kong Island|22.263|114.184|2
Honiara|-9.433|159.95|2
Honolulu|21.307|-157.858|2
Horlivka|48.3|38.017|2
Hormuz|26.57|56.25|3
Houston|29.763|-95.363|2
Howrah|22.577|88.319|2
Hsinchu|24.804|120.969|2
Huai'an|33.589|119.019|2
Huaibei|33.974|116.792|2
Huainan|32.626|116.997|2
Hubballi|15.348|75.134|2
Huizhou|23.111|114.415|2
Huludao|40.752|120.836|2
Hungarian|47.17|19.38|0|Hungary
Hungary|47.17|19.38|1
Huzhou|30.87|120.093|2
Hyderabad|17.384|78.456|2
H̱olon|32.01|34.779|2
Ibadan|7.378|3.906|2
Iceland|65|-18.58|1
Illinois|40.0|-89.2|1
Ilorin|8.497|4.542|2
Incheon|37.456|126.705|2
India|22.8|79.53|1
Indian|22.8|79.53|0|India
Indianapolis|39.768|-86.158|2
Indonesia|-0.19|114.01|1
Indonesian|-0.19|114.01|0|Indonesia
Indore|22.718|75.833|2
Ipoh|4.584|101.083|2
Iran|32.53|54.44|1
Iranian|32.53|54.44|0|Iran
Iraq|33.01|43.77|1
Iraqi|33.01|43.77|0|Iraq
Ireland|53.16|-8.14|1
Irkutsk|52.296|104.291|2
Irvine|33.669|-117.823|2
Isfahan|32.652|51.675|2
Islamabad|33.721|73.043|2
Isle of Man|54.22|-4.54|1
Israel|31.45|35|1
Israeli|31.45|35|0|Israel
Istanbul|41.014|28.95|2
Italian|43.49|12.3|0|Italy
Italy|43.49|12.3|1
Ivano-Frankivsk|48.923|24.712|2
Ivanovo|57.0|40.973|2
Ivory Coast|7.63|-5.57|1
Izhevsk|56.852|53.199|2
Iztapalapa|19.355|-99.062|2
Jabalpur|23.167|79.95|2
Jabālyā|31.527|34.483|2
Jacksonville|30.332|-81.656|2
Jaipur|26.92|75.788|2
Jakarta|-6.215|106.845|2
Jalandhar|31.326|75.579|2
Jamaica|18.16|-77.31|1
Jamestown|-15.925|-5.718|2
Jamshedpur|22.803|86.185|2
Japan|36.63|137.88|1
Japanese|36.63|137.88|0|Japan
Jeddah|21.49|39.19|3
Jepara|-6.592|110.671|2
Jersey City|40.728|-74.078|2
Jerusalem|31.78|35.22|3
Jiading|31.386|121.245|2
Jiangmen|22.583|113.083|2
Jiangyin|31.911|120.263|2
Jiaozuo|35.239|113.239|2
Jiaxing|30.752|120.75|2
Jieyang|23.542|116.366|2
Jilin|43.847|126.561|2
Jinan|36.668|116.997|2
Jingzhou|30.35|112.19|2
Jing’an|31.22|121.416|2
Jinhua|29.107|119.644|2
Jining|35.405|116.581|2
Jinjiang|24.82|118.574|2
Jinshan|30.836|121.294|2
Jinzhong|37.684|112.755|2
Jiujiang|29.705|116.002|2
Jodhpur|26.268|73.006|2
Johannesburg|-26.202|28.044|2
Johor Bahru|1.466|103.758|2
Jordan|31.24|36.76|1
João Pessoa|-7.115|-34.863|2
Juba|4.852|31.582|2
Kabul|34.528|69.172|2
Kaduna|10.526|7.439|2
Kaifeng|34.799|114.307|2
Kakamega|0.284|34.752|2
Kaliningrad|54.706|20.511|2
Kalininskiy|59.997|30.39|2
Kallakurichi|11.734|78.959|2
Kaluga|54.531|36.27|2
Kalyān|19.244|73.136|2
Kamensk-Ural’skiy|56.406|61.933|2
Kampala|0.316|32.582|2
Kampung Baru Subang|3.15|101.533|2
Kamyanske|48.517|34.606|2
Kananga|-5.896|22.417|2
Kanayannur|9.967|76.267|2
Kano|12.0|8.517|2
Kanpur|26.465|80.35|2
Kansas City|39.1|-94.579|2
Kaohsiung|22.616|120.313|2
Karachi|24.861|67.01|2
Karaj|35.833|50.992|2
Karbala|32.616|44.025|2
Kashan|33.982|51.428|2
Kathmandu|27.702|85.321|2
Kawasaki|35.521|139.717|2
Kayseri|38.732|35.485|2
Kazakh|48.36|67.25|0|Kazakhstan
Kazakhstan|48.36|67.25|1
Kazan|55.789|49.122|2
Keelung|25.131|121.741|2
Kelar|34.628|45.319|2
Kemerovo|55.354|86.104|2
Kenya|0.6|37.8|1
Kenyan|0.6|37.8|0|Kenya
Kerman|30.283|57.079|2
Kermanshah|34.314|47.065|2
Khabarovsk|48.462|135.097|2
Khan Younis|31.34|34.3|3
Kharg|29.24|50.32|3
Kharg Island|29.24|50.32|3
Kharkiv|49.99|36.23|3
Khartoum|15.552|32.532|2
Khartoum North|15.649|32.535|2
Khimki|55.9|37.428|2
Khmelnytskyi|49.418|26.979|2
Khomeynī Shahr|32.686|51.536|2
Khoroshëvo-Mnevniki|55.784|37.471|2
Khorramabad|33.488|48.356|2
Khorramshahr|30.441|48.184|2
Khulna|22.81|89.564|2
Khān Yūnis|31.34|34.306|2
Khānaqīn|34.348|45.391|2
Khūy|38.55|44.952|2
Kiev|50.45|30.52|3
Kigali|-1.95|30.059|2
Kikolo|-8.781|13.334|2
Kingston|17.997|-76.794|2
Kingstown|13.155|-61.227|2
Kinshasa|-4.328|15.314|2
Kiribati|1.85|-157.37|1
Kirkuk|35.468|44.392|2
Kirov|58.598|49.658|2
Kisangani|0.515|25.191|2
Kitakyushu|33.852|130.85|2
Kobe|34.691|135.183|2
Kolkata|22.563|88.363|2
Kolwezi|-10.715|25.467|2
Komsomolsk-on-Amur|50.55|137.01|2
Konya|37.871|32.485|2
Kosovo|42.6|20.9|1
Kostroma|57.766|40.928|2
Kota|25.183|75.839|2
Kovrov|56.358|41.319|2
Kowloon|22.317|114.183|2
Kraków|50.061|19.937|2
Krasnodar|45.045|38.982|2
Krasnogvargeisky|59.973|30.476|2
Krasnoyarsk|56.037|92.931|2
Kremenchuk|49.063|33.405|2
Kremlin|55.752|37.617|3
Kropyvnytskyi|48.508|32.266|2
Kryvyy Rih|47.906|33.394|2
Kuala Lumpur|3.141|101.687|2
Kumamoto|32.806|130.692|2
Kumasi|6.688|-1.624|2
Kunming|25.039|102.718|2
Kunshan|31.378|120.954|2
Kurgan|55.449|65.343|2
Kursk|51.727|36.185|2
Kuwait|29.32|47.56|1
Kuwaiti|29.32|47.56|0|Kuwait
Kyiv|50.45|30.52|3
Kyoto|35.021|135.754|2
Kyrgyzstan|41.47|74.51|1
Köln|50.933|6.95|2
Küçükçekmece|40.991|28.771|2
Kāshān|34.002|51.439|2
La Paz|-16.5|-68.15|2
Lagos|6.454|3.395|2
Lahore|31.558|74.351|2
Laibin|23.747|109.222|2
Laiwu|36.193|117.657|2
Langfang|39.521|116.715|2
Lanzhou|36.057|103.84|2
Laos|18.49|103.78|1
Laredo|27.506|-99.508|2
Las Vegas|36.175|-115.137|2
Latakia|35.531|35.791|2
Latvia|56.86|24.92|1
Lebanese|33.92|35.88|0|Lebanon
Lebanon|33.92|35.88|1
Lesotho|-29.58|28.23|1
Lexington|37.989|-84.478|2
Lexington-Fayette|38.05|-84.459|2
León de los Aldama|21.122|-101.683|2
Lianyungang|34.598|119.216|2
Liaocheng|36.451|116.002|2
Liberia|6.45|-9.32|1
Libreville|0.392|9.454|2
Libya|27.02|18.07|1
Libyan|27.02|18.07|0|Libya
Liechtenstein|47.14|9.54|1
Lilongwe|-13.967|33.787|2
Lima|-12.043|-77.028|2
Linfen|36.089|111.519|2
Linyi|35.063|118.343|2
Lipetsk|52.588|39.552|2
Lisbon|38.725|-9.15|2
Lithuania|55.32|23.9|1
Liupanshui|26.594|104.833|2
Liuzhou|24.324|109.407|2
Ljubljana|46.051|14.505|2
Lomé|6.129|1.222|2
London|51.509|-0.126|2
Long Beach|33.767|-118.189|2
Longyan|25.075|117.018|2
Longyearbyen|78.223|15.647|2
Los Angeles|34.052|-118.244|2
Louisiana|31.0|-92.0|1
Louisville|38.254|-85.759|2
Luanda|-8.837|13.234|2
Lubumbashi|-11.661|27.479|2
Lucknow|26.839|80.923|2
Ludhiana|30.912|75.854|2
Luhansk|48.568|39.306|2
Luohe|33.574|114.033|2
Luohu District|22.547|114.131|2
Luoyang|34.673|112.437|2
Lusaka|-15.407|28.287|2
Lutsk|50.758|25.35|2
Luxembourg|49.77|6.07|1
Luzhou|28.89|105.426|2
Lu’an|31.736|116.517|2
Lviv|49.838|24.023|2
Lyubertsy|55.677|37.893|2
Lyublino|55.677|37.76|2
Lüliang|37.519|111.144|2
Macao|22.22|113.51|1
Maceió|-9.666|-35.735|2
Madagascar|-19.32|46.74|1
Madinah|24.469|39.614|2
Madrid|40.416|-3.703|2
Madurai|9.919|78.12|2
Magnitogorsk|53.398|59.007|2
Mahābād|36.763|45.722|2
Maianga|-8.847|13.237|2
Maiduguri|11.847|13.157|2
Majuro|7.09|171.38|2
Makassar|-5.149|119.432|2
Makhachkala|42.978|47.5|2
Makiyivka|48.048|37.926|2
Makkah|21.427|39.826|2
Malacca|2.5|101.4|3
Malang|-7.98|112.63|2
Malatya|38.35|38.317|2
Malawi|-13.21|34.28|1
Malaysia|3.62|114.72|1
Maldives|4.2|73.5|1
Male|4.175|73.509|2
Mali|17.32|-3.59|1
Malingao|7.161|124.475|2
Malta|35.89|14.44|1
Malāyer|34.302|48.822|2
Mamoudzou|-12.782|45.229|2
Managua|12.133|-86.25|2
Manama|26.228|50.586|2
Manaus|-3.102|-60.025|2
Mandalay|21.975|96.084|2
Manhattan|40.783|-73.966|2
Manila|14.604|120.982|2
Maoming|21.666|110.914|2
Maputo|-25.966|32.583|2
Maracaibo|10.642|-71.611|2
Mariehamn|60.097|19.935|2
Marigot|18.068|-63.083|2
Mariupol|47.095|37.541|2
Marrakesh|31.634|-8.0|2
Marseille|43.297|5.381|2
Marshall Islands|7.11|171.19|1
Marāgheh|37.392|46.239|2
Mar’ino|55.65|37.717|2
Maseru|-29.317|27.483|2
Mashhad|36.298|59.606|2
Matola|-25.962|32.459|2
Mauritania|20.22|-10.37|1
Mauritius|-20.28|57.57|1
Ma’anshan|31.686|118.51|2
Mbabane|-26.317|31.133|2
Mbuji-Mayi|-6.136|23.59|2
Meads|38.413|-82.709|2
Medan|3.583|98.667|2
Medellín|6.245|-75.572|2
Meerut|28.98|77.706|2
Meishan|30.044|103.837|2
Meizhou|24.289|116.118|2
Melbourne|-37.814|144.963|2
Memphis|35.15|-90.049|2
Mexicali|32.628|-115.454|2
Mexican|23.92|-102.15|0|Mexico
Mexico|23.92|-102.15|1
Mexico City|19.428|-99.128|2
Miami|25.774|-80.194|2
Mianyang|31.468|104.682|2
Miass|55.046|60.108|2
Michigan|44.3|-85.4|1
Micronesia|6.89|158.23|1
Milan|45.464|9.19|2
Milwaukee|43.039|-87.906|2
Minhang|31.109|121.375|2
Minneapolis|44.98|-93.264|2
Minnesota|46.3|-94.3|1
Minsk|53.9|27.567|2
Mississauga|43.579|-79.658|2
Mogadishu|2.037|45.344|2
Moldova|47.19|28.47|1
Mombasa|-4.055|39.664|2
Monaco|43.75|7.41|1
Mongolia|46.96|103.12|1
Monrovia|6.301|-10.797|2
Montenegro|42.79|19.24|1
Monterrey|25.684|-100.317|2
Montevideo|-34.903|-56.188|2
Montréal|45.509|-73.588|2
Montserrat|16.74|-62.19|1
Morelia|19.701|-101.184|2
Moroccan|29.77|-8.73|0|Morocco
Morocco|29.77|-8.73|1
Moroni|-11.702|43.255|2
Morādābād|28.839|78.777|2
Moscow|55.752|37.618|2
Mosul|36.335|43.119|2
Mozambique|-17.2|35.6|1
Mukalla|14.542|49.124|2
Mulenvos|-8.867|13.334|2
Multan|30.197|71.478|2
Mumbai|19.073|72.883|2
Munich|48.137|11.575|2
Murmansk|68.968|33.099|2
Muscat|23.584|58.408|2
Muzaffarābād|34.37|73.471|2
Mwanza|-2.517|32.9|2
Myanmar|21.15|96.49|1
Mykolayiv|46.976|31.993|2
Mysuru|12.298|76.639|2
Mytishchi|55.911|37.73|2
Mérida|20.967|-89.623|2
N'Djamena|12.107|15.044|2
Naberezhnyye Chelny|55.737|52.42|2
Nagoya|35.181|136.906|2
Nagpur|21.146|79.085|2
Nairobi|-1.283|36.817|2
Najaf|32.026|44.346|2
Najafgarh|28.609|76.98|2
Najafābād|32.635|51.365|2
Nalchik|43.498|43.619|2
Namangan|40.998|71.673|2
Namibia|-22.07|17.2|1
Nampula|-15.116|39.267|2
Nanchang|28.684|115.853|2
Nanchong|30.795|106.085|2
Nanjing|32.062|118.778|2
Nanning|22.817|108.317|2
Nantong|32.03|120.875|2
Nanyang|33.005|112.547|2
Naples|40.852|14.268|2
Narela|28.853|77.093|2
Nashik|19.997|73.791|2
Nashville|36.166|-86.784|2
Nasimshahr|35.565|51.158|2
Nasiriyah|31.058|46.257|2
Nassau|25.058|-77.343|2
Nasīm Shahr|35.565|51.163|2
Natal|-5.795|-35.209|2
Natanz|33.72|51.73|3
Naucalpan de Juárez|19.479|-99.24|2
Nauru|-0.52|166.93|1
Navi Mumbai|19.037|73.016|2
Nay Pyi Taw|19.745|96.13|2
Nazran|43.226|44.773|2
Naz̧arābād|35.954|50.606|2
Neihu|25.081|121.588|2
Neijiang|29.584|105.062|2
Nepal|28.26|83.95|1
Netanya|32.333|34.86|2
Nevada|39.3|-116.6|1
New Caledonia|-21.32|165.48|1
New Delhi|28.621|77.215|2
New Orleans|29.955|-90.075|2
New South Memphis|35.087|-90.057|2
New Taipei City|25.062|121.457|2
New Territories|22.424|114.111|2
New York City|40.714|-74.006|2
New Zealand|-43.95|170.61|1
Newark|40.736|-74.172|2
Neyshābūr|36.213|58.796|2
Niamey|13.514|2.11|2
Nicaragua|12.85|-85.03|1
Nicosia|35.173|33.354|2
Niger|17.41|9.33|1
Nigeria|9.59|8.08|1
Nigerian|9.59|8.08|0|Nigeria
Niigata|37.923|139.041|2
Ningbo|29.878|121.549|2
Niue|-19.05|-169.87|1
Nizhnekamsk|55.638|51.815|2
Nizhnevartovsk|60.934|76.553|2
Nizhniy Novgorod|56.329|44.002|2
Nizhny Tagil|57.919|59.965|2
Norfolk Island|-29.05|167.95|1
North Korea|40.14|127.16|1
North Macedonia|41.6|21.68|1
North Sea|56.5|3.0|1
Northern Mariana Islands|15.18|145.74|1
Norway|63.79|12.16|1
Norwegian|63.79|12.16|0|Norway
Nouakchott|18.086|-15.979|2
Nova Iguaçu|-22.759|-43.451|2
Novocherkassk|47.422|40.094|2
Novokuznetsk|53.758|87.136|2
Novorossiysk|44.72|37.78|3
Novosibirsk|55.023|82.932|2
Novozavodskyi|51.489|31.256|2
Nowrangapur|19.231|82.548|2
Nuuk|64.183|-51.722|2
Nyzhnodniprovsk|48.475|35.117|2
Oakland|37.804|-122.271|2
Obolon|50.513|30.506|2
Odesa|46.48|30.73|3
Ohio|40.3|-82.8|1
Okayama|34.65|133.933|2
Oklahoma|35.6|-97.5|1
Oklahoma City|35.468|-97.516|2
Omaha|41.256|-95.94|2
Oman|20.56|56.06|1
Omani|20.56|56.06|0|Oman
Omdurman|15.645|32.478|2
Omsk|54.992|73.369|2
Onitsha|6.15|6.786|2
Oran|35.699|-0.636|2
Oranjestad|12.524|-70.027|2
Ordos|39.609|109.782|2
Orenburg|51.767|55.099|2
Orlando|28.538|-81.379|2
Orsk|51.232|58.488|2
Orël|52.969|36.079|2
Orūmīyeh|37.553|45.076|2
Osaka|34.694|135.501|2
Oslo|59.913|10.746|2
Ottawa|45.411|-75.698|2
Ouagadougou|12.366|-1.534|2
Padang|-0.949|100.354|2
Pago Pago|-14.278|-170.702|2
Pakistan|29.88|69.17|1
Pakistani|29.88|69.17|0|Pakistan
Palau|7.51|134.58|1
Palembang|-2.917|104.746|2
Palestinian Territory|31.95|35.25|1
Palikir|6.925|158.161|2
Panama|8.53|-80.11|1
Panama Canal|9.1|-79.7|3
Panama City|8.994|-79.52|2
Panjin|41.121|122.074|2
Panzhihua|26.585|101.713|2
Papeete|-17.535|-149.568|2
Papua New Guinea|-6.6|144.23|1
Paraguay|-23.21|-58.44|1
Paramaribo|5.866|-55.167|2
Paranaque City|14.482|121.017|2
Paris|48.853|2.349|2
Pasig City|14.587|121.061|2
Patna|25.594|85.136|2
Pekanbaru|0.517|101.442|2
Pennsylvania|40.9|-77.8|1
Pentagon|38.871|-77.056|3
Penza|53.196|45.011|2
Perm|58.01|56.25|2
Permian Basin|31.9|-102.3|1
Persian Gulf|26.9|51.5|1
Perth|-31.952|115.861|2
Peru|-9.11|-74.42|1
Peshawar|34.008|71.578|2
Pest|47.5|19.083|2
Petaling Jaya|3.107|101.607|2
Petaẖ Tiqva|32.087|34.887|2
Petropavlovsk-Kamchatsky|53.064|158.628|2
Petrozavodsk|61.785|34.347|2
Philadelphia|39.952|-75.164|2
Philippine|15.95|121.42|0|Philippines
Philippines|15.95|121.42|1
Philipsburg|18.026|-63.046|2
Phnom Penh|11.562|104.916|2
Phoenix|33.448|-112.074|2
Pietermaritzburg|-29.617|30.393|2
Pikine|14.765|-17.391|2
Pimpri|18.623|73.807|2
Pimpri-Chinchwad|18.619|73.804|2
Pingdingshan|33.731|113.316|2
Pingxiang|27.617|113.854|2
Piranshahr|36.701|45.141|2
Pitcairn|-24.36|-128.32|1
Pittsburgh|40.441|-79.996|2
Plano|33.02|-96.699|2
Plymouth|16.706|-62.213|2
Podgorica|42.441|19.263|2
Podolsk|55.424|37.555|2
Pointe-Noire|-4.776|11.864|2
Poland|52.11|19.42|1
Polish|52.11|19.42|0|Poland
Poltava|49.589|34.554|2
Port Harcourt|4.777|7.013|2
Port Louis|-20.162|57.499|2
Port Moresby|-9.477|147.151|2
Port Said|31.265|32.302|2
Port of Spain|10.667|-61.519|2
Port-au-Prince|18.543|-72.339|2
Portland|45.523|-122.676|2
Porto Alegre|-30.033|-51.23|2
Porto-Novo|6.496|2.604|2
Portugal|39.65|-7.98|1
Prague|50.088|14.421|2
Praia|14.932|-23.513|2
Pravyi Bereh|47.115|37.585|2
Prayagraj|25.445|81.843|2
Pretoria|-25.745|28.188|2
Primorsk|60.34|28.7|3
Pristina|42.673|21.167|2
Prokop’yevsk|53.915|86.719|2
Pskov|57.819|28.332|2
Pudong|31.24|121.501|2
Puebla|19.048|-98.207|2
Puerto Rico|18.23|-66.48|1
Pune|18.52|73.855|2
Puning|23.311|116.169|2
Putian|25.439|119.01|2
Putuo|31.251|121.39|2
Puxi|31.244|121.466|2
Puyang|29.457|119.889|2
Pyongyang|39.034|125.754|2
Pākdasht|35.479|51.683|2
Qarchak|35.429|51.578|2
Qatar|25.3|51.18|1
Qatari|25.3|51.18|0|Qatar
Qazvin|36.269|50.004|2
Qingdao|36.065|120.38|2
Qingpu|31.154|121.114|2
Qingyang|35.71|107.645|2
Qingyuan|23.7|113.033|2
Qinhuangdao|39.941|119.589|2
Qinzhou|21.982|108.651|2
Qiqihar|47.339|123.962|2
Qods|35.721|51.109|2
Quanzhou|24.914|118.586|2
Queens|40.681|-73.837|2
Quetta|30.184|67.001|2
Quezon City|14.649|121.051|2
Quito|-0.23|-78.525|2
Qujing|25.483|103.783|2
Quzhou|28.959|118.869|2
Qā’em Shahr|36.467|52.868|2
Rabat|34.013|-6.833|2
Rafah|31.29|34.25|3
Raipur|21.233|81.633|2
Rajshahi|24.374|88.601|2
Raleigh|35.772|-78.639|2
Ramadi|33.421|43.308|2
Ramat Gan|32.082|34.811|2
Ranchi|23.343|85.309|2
Rangpur|25.747|89.252|2
Ras Laffan|25.91|51.6|3
Ras Tanura|26.64|50.16|3
Rasapūdipalem|17.733|83.316|2
Rasht|37.276|49.589|2
Rawalpindi|33.597|73.048|2
Rayon KTZ|49.943|36.37|2
Ra’s Bayrūt|33.9|35.483|2
Recife|-8.054|-34.881|2
Red Sea|20.0|38.5|1
Reno|39.53|-119.814|2
Republic of the Congo|-0.84|15.22|1
Riga|56.946|24.106|2
Rio de Janeiro|-22.906|-43.182|2
Rishon LeTsiyyon|31.971|34.789|2
Riverside|33.953|-117.396|2
Rivne|50.62|26.237|2
Riyadh|24.688|46.722|2
Road Town|18.427|-64.621|2
Rohini|28.743|77.068|2
Romania|45.85|24.98|1
Romanian|45.85|24.98|0|Romania
Rome|41.892|12.511|2
Rosario|-32.947|-60.639|2
Roseau|15.302|-61.388|2
Rostov-on-Don|47.22|39.708|2
Rotterdam|51.922|4.479|2
Rubtsovsk|51.515|81.206|2
Rui’an|27.776|120.659|2
Russia|56.0|44.0|1
Russian|56.0|44.0|0|Russia
Rutchenkivskyi|47.976|37.697|2
Rwanda|-1.99|29.92|1
Ryazan’|54.627|39.704|2
Rybinsk|58.046|38.838|2
Rājkot|22.292|70.793|2
Sabzevar|36.213|57.682|2
Sacramento|38.582|-121.494|2
Sadr City|33.389|44.458|2
Sagamihara|35.567|139.242|2
Saint Barthelemy|17.9|-62.84|1
Saint Helena|-15.96|-5.72|1
Saint Helier|49.188|-2.105|2
Saint Kitts and Nevis|17.33|-62.75|1
Saint Lucia|13.89|-60.97|1
Saint Paul|44.944|-93.093|2
Saint Petersburg|59.939|30.314|2
Saint Pierre and Miquelon|46.94|-56.33|1
Saint Vincent and the Grenadines|13.25|-61.2|1
Saint-Denis|-20.882|55.45|2
Saint-Pierre|46.779|-56.177|2
Saipan|15.212|145.755|2
Saitama|35.908|139.657|2
Sakai|34.582|135.467|2
Salavat|53.383|55.911|2
Saltillo|25.426|-100.98|2
Saltivka|50.022|36.349|2
Salé|34.053|-6.798|2
Samara|53.208|50.136|2
Samarinda|-0.492|117.146|2
Samoa|-13.63|-172.44|1
San Antonio|29.424|-98.494|2
San Diego|32.716|-117.165|2
San Francisco|37.775|-122.419|2
San Jose|37.339|-121.895|2
San Juan|18.466|-66.106|2
San Luis Potosí|22.152|-100.971|2
San Marino|43.937|12.446|2
San Pedro Sula|15.506|-88.026|2
San Salvador|13.689|-89.187|2
Sanaa|15.355|44.206|2
Sanandaj|35.315|46.999|2
Sanhe|39.98|117.069|2
Santa Ana|33.746|-117.868|2
Santa Cruz de la Sierra|-17.786|-63.181|2
Santiago|-33.457|-70.648|2
Santiago de Querétaro|20.588|-100.388|2
Santiago de los Caballeros|19.45|-70.691|2
Santo Domingo|18.472|-69.892|2
Santo Domingo Este|18.485|-69.848|2
Santo Domingo Oeste|18.5|-70.0|2
Sanya|18.254|109.509|2
Sao Tome and Principe|0.24|6.61|1
Sapporo|43.067|141.35|2
Saqqez|36.25|46.273|2
Sarajevo|43.849|18.356|2
Saransk|54.185|45.172|2
Saratov|51.54|45.99|2
Sargodha|32.086|72.674|2
Sari|36.563|53.06|2
Saudi|24.09|44.67|0|Saudi Arabia
Saudi Arabia|24.09|44.67|1
Seattle|47.606|-122.332|2
Semarang|-6.993|110.421|2
Sendai|38.267|140.867|2
Senegal|14.36|-14.47|1
Seongnam-si|37.439|127.138|2
Seoul|37.566|126.978|2
Serang|-6.115|106.154|2
Serbia|44.21|20.81|1
Serbian|44.21|20.81|0|Serbia
Setagaya|35.642|139.647|2
Sevastopol|44.608|33.521|2
Severnyy|55.936|37.549|2
Severodvinsk|64.558|39.83|2
Seychelles|-4.66|55.48|1
Shah Alam|3.085|101.533|2
Shahrud|36.418|54.976|2
Shahrīār|35.659|51.058|2
Shakhty|47.719|40.216|2
Shanghai|31.222|121.458|2
Shangqiu|34.414|115.656|2
Shangrao|28.452|117.943|2
Shangyu|30.016|120.871|2
Shantou|23.355|116.679|2
Shaoguan|24.8|113.583|2
Shaoxing|30.002|120.579|2
Shaoyang|27.238|111.462|2
Sharjah|25.334|55.412|2
Shenyang|41.792|123.433|2
Shenzhen|22.546|114.068|2
Shevchenkivskyi|50.464|30.466|2
Shijiazhuang|38.041|114.479|2
Shiraz|29.61|52.531|2
Shivaji Nagar|18.53|73.853|2
Shiyan|32.648|110.778|2
Shizuishan|38.981|106.389|2
Sholapur|17.672|75.91|2
Shubrā al Khaymah|30.125|31.251|2
Shulin|24.991|121.422|2
Shymkent|42.31|69.6|2
Shāhīn Shahr|32.858|51.553|2
Sialkot|32.493|74.531|2
Sidon|33.558|35.371|2
Sierra Leone|8.57|-11.79|1
Silicon Valley|37.39|-122.06|3
Simele|36.858|42.85|2
Simferopol|44.957|34.111|2
Singapore|1.3|103.82|3
Sint Maarten|18.05|-63.06|1
Sirjan|29.451|55.681|2
Skopje|41.996|21.431|2
Slovakia|48.71|19.47|1
Slovenia|46.12|14.8|1
Smolensk|54.778|32.051|2
Sochi|43.597|39.725|2
Sofia|42.698|23.324|2
Sokoto|13.063|5.243|2
Solomon Islands|-9.62|160.17|1
Somali|4.74|45.68|0|Somalia
Somalia|4.74|45.68|1
Songjiang|31.034|121.223|2
Sorocaba|-23.502|-47.458|2
Soshanguve|-25.473|28.099|2
South Africa|-28.97|25.19|1
South Boston|42.333|-71.049|2
South China Sea|13.0|114.0|1
South Georgia and the South Sandwich Islands|-54.36|-36.69|1
South Korea|36.45|127.87|1
South Sudan|7.31|30.25|1
South Tangerang|-6.289|106.718|2
Soweto|-26.268|27.858|2
Spain|40.37|-3.57|1
Spanish|40.37|-3.57|0|Spain
Sri Lanka|7.61|80.7|1
Srinagar|34.086|74.806|2
St. Louis|38.627|-90.198|2
St. Petersburg|27.771|-82.679|2
Stanley|-51.694|-57.857|2
Staryy Oskol|51.303|37.846|2
Staten Island|40.562|-74.14|2
Stavropol|45.034|41.964|2
Sterlitamak|53.638|55.953|2
Stockholm|59.329|18.069|2
Stockton|37.958|-121.291|2
Strait of Gibraltar|35.95|-5.6|3
Strait of Hormuz|26.57|56.25|3
Strait of Malacca|2.5|101.4|3
Strogino|55.818|37.412|2
Subang Jaya|3.044|101.581|2
Sucre|-19.033|-65.263|2
Sudan|15.97|29.91|1
Sudanese|15.97|29.91|0|Sudan
Suez|29.97|32.53|3
Suez Canal|30.5|32.34|3
Sulaymaniyah|35.565|45.433|2
Sulţānah|24.493|39.586|2
Sumayl|36.858|42.848|2
Sumy|50.917|34.799|2
Suqian|33.949|118.296|2
Surabaya|-7.249|112.751|2
Surat|21.196|72.83|2
Surgut|61.258|73.418|2
Suriname|4.13|-55.91|1
Suva|-18.137|178.425|2
Suwon|37.291|127.009|2
Suzhou|31.304|120.595|2
Sweden|62.43|16.25|1
Swedish|62.43|16.25|0|Sweden
Swiss|46.8|8.21|0|Switzerland
Switzerland|46.8|8.21|1
Sydney|-33.868|151.207|2
Sykhiv|49.794|24.063|2
Syktyvkar|61.664|50.816|2
Syria|35.02|38.49|1
Syrian|35.02|38.49|0|Syria
Syzran|53.158|48.468|2
São Bernardo do Campo|-23.694|-46.565|2
São José dos Campos|-23.179|-45.887|2
São Luís|-2.53|-44.303|2
São Paulo|-23.547|-46.636|2
Sāmarrā’|34.196|43.886|2
Sāveh|35.021|50.357|2
Tabriz|38.08|46.292|2
Taganrog|47.236|38.905|2
Taguig|14.524|121.079|2
Taicang|31.448|121.094|2
Taichung|24.147|120.684|2
Tainan|22.991|120.213|2
Taipei|25.053|121.526|2
Taiwan|23.75|120.96|1
Taiwan Strait|24.5|119.5|3
Taiwanese|23.75|120.96|0|Taiwan
Taiyuan|37.869|112.56|2
Taiz|13.58|44.021|2
Taizhou|32.491|119.908|2
Tai’an|36.185|117.12|2
Tajikistan|38.53|71.03|1
Takeo|10.991|104.785|2
Tallinn|59.437|24.754|2
Tambov|52.736|41.441|2
Tampa|27.948|-82.458|2
Tangerang|-6.178|106.63|2
Tangier|35.767|-5.8|2
Tangshan|39.644|118.183|2
Tanzania|-6.27|34.79|1
Taoyuan|24.994|121.297|2
Tarawa|1.328|172.977|2
Tashkent|41.265|69.216|2
Tasikmalaya|-7.327|108.221|2
Tbilisi|41.691|44.834|2
Tegucigalpa|14.082|-87.207|2
Tehran|35.694|51.422|2
Tel Aviv|32.081|34.781|2
Teni|10.011|77.478|2
Teresina|-5.089|-42.802|2
Ternopil|49.554|25.591|2
Texas|31.5|-99.3|1
Thai|15.1|101|0|Thailand
Thailand|15.1|101|1
Thanh Hóa|19.8|105.767|2
The Bronx|40.85|-73.866|2
The Netherlands|52.28|5.63|1
The Valley|18.217|-63.058|2
Thimphu|27.466|89.642|2
Thiruvananthapuram|8.486|76.949|2
Thāne|19.197|72.964|2
Tianjin|39.142|117.177|2
Tianshui|34.58|105.742|2
Tijuana|32.503|-117.004|2
Timor Leste|-8.81|125.92|1
Tirana|41.327|19.819|2
Tiruchirappalli|10.816|78.697|2
Tirunelveli|8.727|77.684|2
Tiruppur|11.115|77.355|2
Togo|8.52|0.96|1
Tokyo|35.69|139.692|2
Toledo|41.664|-83.555|2
Tolyatti|53.53|49.346|2
Tomsk|56.5|84.982|2
Tonga|-21.17|-175.22|1
Toronto|43.706|-79.399|2
Torreón|25.544|-103.419|2
Touba|14.862|-15.875|2
Trinidad and Tobago|10.42|-61.29|1
Tripoli|32.887|13.187|2
Trujillo|-8.116|-79.03|2
Tsentralnyi|47.098|37.548|2
Tucson|32.222|-110.926|2
Tula|54.196|37.618|2
Tulsa|36.154|-95.993|2
Tunis|36.819|10.166|2
Tunisia|34.09|9.55|1
Turin|45.07|7.687|2
Turkey|39.06|35.41|1
Turkish|39.06|35.41|0|Turkey
Turkmenistan|39.13|59.45|1
Turks and Caicos Islands|21.81|-71.74|1
Tver|56.858|35.901|2
Tyumen|57.152|65.527|2
Türkiye|39.06|35.41|1
U.S.|39.89|-98.82|0|United States
U.S. Virgin Islands|17.74|-64.77|1
UAE|23.9|54.3|1
UK|53.83|-2.41|0|United Kingdom
US|39.89|-98.82|0|United States
USA|39.89|-98.82|0|United States
Uganda|1.27|32.37|1
Ukraine|49.2|31.32|1
Ukrainian|49.2|31.32|0|Ukraine
Ulan Bator|47.908|106.883|2
Ulan-Ude|51.826|107.6|2
Ulsan|35.537|129.317|2
Ulyanovsk|54.328|48.387|2
United Arab Emirates|23.9|54.3|1
United Kingdom|53.83|-2.41|1
United States|39.89|-98.82|1
Uruguay|-32.79|-56.03|1
Ussuriysk|43.805|131.957|2
Ust-Luga|59.67|28.4|3
Uzbekistan|41.78|63.29|1
Vadodara|22.299|73.208|2
Vaduz|47.142|9.522|2
Valencia|10.162|-68.0|2
Valenzuela|14.7|120.967|2
Valletta|35.9|14.515|2
Vanuatu|-15.23|166.85|1
Varanasi|25.317|83.01|2
Varāmīn|35.324|51.646|2
Vasyl'evsky Ostrov|59.941|30.254|2
Vatican|41.9|12.43|1
Vatican City|41.903|12.454|2
Velikiy Novgorod|58.521|31.271|2
Venezuela|7.12|-66.18|1
Venezuelan|7.12|-66.18|0|Venezuela
Verhunskyi|48.586|39.372|2
Viana|-8.906|13.375|2
Victoria|-4.62|55.455|2
Vienna|48.208|16.372|2
Vientiane|17.967|102.6|2
Vietnam|16.55|106.35|1
Vietnamese|16.55|106.35|0|Vietnam
Vijayawada|16.507|80.647|2
Vilnius|54.689|25.28|2
Vinh|18.673|105.692|2
Vinnytsya|49.232|28.469|2
Virginia|37.5|-78.8|1
Virginia Beach|36.853|-75.978|2
Virār|19.456|72.811|2
Visakhapatnam|17.68|83.202|2
Vladikavkaz|43.041|44.67|2
Vladimir|56.139|40.4|2
Vladivostok|43.106|131.874|2
Volgodonsk|47.511|42.153|2
Volgograd|48.714|44.498|2
Vologda|59.224|39.884|2
Volzhsky|48.786|44.78|2
Voronezh|51.668|39.192|2
Vyhurivshchyna-Troyeshchyna|50.511|30.603|2
Vykhino-Zhulebino|55.702|37.812|2
Wall Street|40.706|-74.009|3
Wallis and Futuna|-14.29|-178.13|1
Wanxian|30.816|108.374|2
Wanzhou|30.765|108.396|2
Warangal|18.0|79.583|2
Warri|5.517|5.75|2
Warsaw|52.23|21.012|2
Washington|38.9|-77.04|2
Weifang|36.71|119.102|2
Weihai|37.509|122.114|2
Weinan|34.504|109.509|2
Wellington|-41.287|174.776|2
Wenzhou|27.999|120.667|2
West Bank|32.0|35.25|1
West Island|-12.157|96.823|2
West Jerusalem|31.782|35.22|2
West Raleigh|35.787|-78.664|2
Western Sahara|24.21|-12.27|1
White House|38.898|-77.037|3
Wichita|37.692|-97.338|2
Windhoek|-22.559|17.083|2
Winnipeg|49.884|-97.147|2
Wisconsin|44.6|-89.9|1
Wuhan|30.583|114.267|2
Wuhu|31.353|118.429|2
Wuwei|37.927|102.632|2
Wuxi|31.569|120.289|2
Wuzhong|37.987|106.201|2
Wuzhou|23.481|111.288|2
Xiamen|24.48|118.082|2
Xiangtan|27.85|112.9|2
Xiangyang|32.042|112.145|2
Xianyang|34.338|108.703|2
Xiaogan|30.927|113.922|2
Xingtai|37.062|114.493|2
Xining|36.626|101.757|2
Xinxiang|35.19|113.802|2
Xinyang|32.123|114.066|2
Xinyu|27.804|114.933|2
Xizhi|25.066|121.66|2
Xi’an|34.258|108.929|2
Xuancheng|30.953|118.755|2
Xuchang|34.032|113.863|2
Xuhui|31.196|121.447|2
Xuzhou|34.204|117.284|2
Yakutsk|62.031|129.723|2
Yamoussoukro|6.821|-5.277|2
Yanbu|24.09|38.06|3
Yancheng|33.358|120.157|2
Yangjiang|21.856|111.963|2
Yangon|16.805|96.156|2
Yangpu|31.262|121.519|2
Yangquan|37.858|113.563|2
Yangzhou|32.397|119.436|2
Yantai|37.476|121.441|2
Yaoundé|3.867|11.517|2
Yaren|-0.551|166.925|2
Yaroslavl|57.63|39.874|2
Yasenevo|55.607|37.52|2
Yazd|31.897|54.367|2
Yekaterinburg|56.857|60.615|2
Yemen|15.94|47.52|1
Yemeni|15.94|47.52|0|Yemen
Yerevan|40.178|44.513|2
Yibin|28.759|104.64|2
Yichang|30.714|111.285|2
Yichun|27.833|114.4|2
Yinchuan|38.468|106.273|2
Yiwu|29.315|120.077|2
Yixing|31.361|119.82|2
Yokohama|35.433|139.65|2
Yongkang|23.024|120.256|2
Yongzhou|26.424|111.613|2
Yoshkar-Ola|56.639|47.891|2
Yueyang|29.375|113.095|2
Yulin|22.631|110.147|2
Yunfu|22.928|112.038|2
Yuzhno-Sakhalinsk|46.954|142.736|2
Zagreb|45.814|15.978|2
Zahedan|29.496|60.863|2
Zambia|-13.46|27.81|1
Zamboanga|6.91|122.074|2
Zanjan|36.676|48.496|2
Zanzibar|-6.164|39.198|2
Zaozhuang|34.865|117.554|2
Zapopan|20.721|-103.387|2
Zaporizhzhia nuclear|47.51|34.59|3
Zaporizhzhya|47.852|35.117|2
Zarichnyi|50.904|34.809|2
Zarqa|32.073|36.088|2
Zelenograd|55.983|37.181|2
Zhabei|31.259|121.46|2
Zhangjiagang|31.865|120.539|2
Zhanjiang|21.234|110.387|2
Zhaoqing|23.049|112.461|2
Zhaotong|27.317|103.717|2
Zhengzhou|34.758|113.649|2
Zhenjiang|32.211|119.455|2
Zhongshan|22.523|113.379|2
Zhongwei|37.511|105.191|2
Zhoushan|29.989|122.205|2
Zhu Cheng City|35.995|119.403|2
Zhubei|24.838|121.008|2
Zhuhai|22.277|113.568|2
Zhulebino|55.7|37.85|2
Zhumadian|32.984|114.026|2
Zhuzhou|27.833|113.15|2
Zhytomyr|50.262|28.679|2
Zibo|36.791|118.063|2
Zigong|29.342|104.777|2
Zimbabwe|-19|29.85|1
Ziyang|30.121|104.648|2
Zlatoust|55.172|59.655|2
Zunyi|27.687|106.907|2
"""
PLACES = {r[0]: (float(r[1]), float(r[2]), int(r[3]), r[-1] if len(r) > 4 else r[0]) for r in (ln.split("|") for ln in _RAW.splitlines() if ln)}
_RX = re.compile(r"(?<![\w-])(" + "|".join(re.escape(n) for n in sorted(PLACES, key=len, reverse=True)) + r")(?![\w])")
_NOT = re.compile(r"\b(?:New|Little|South|North|West|East)\s+$")


def find(title: str, text: str = ""):
    """(name, latitude, longitude, is it a whole area) or None. The headline first, then the summary. An exact place beats its country; otherwise the first one named."""
    for s in (title, text):
        hits = [m for m in _RX.finditer(s or "") if not _NOT.search(s[:m.start()])]
        if hits:
            best = max(hits, key=lambda m: (min(PLACES[m[1]][2], 2), -m.start()))
            a, b, k, name = PLACES[best[1]]
            return name, a, b, k < 2
    return None
