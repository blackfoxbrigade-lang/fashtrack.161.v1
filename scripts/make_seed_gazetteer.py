"""Writes config/gazetteer_seed.json: a small hand-made fallback so province/city tagging works before the full
GeoNames gazetteer is built (scripts/build_gazetteer.py). Coordinates and populations are approximate."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import geo

# name, ISO3, lat, lng, population (approx), admin1 name ('' if none)
ROWS = """Istanbul|TUR|41.01|28.98|15500000|Istanbul
Ankara|TUR|39.93|32.86|5600000|Ankara
Izmir|TUR|38.42|27.14|4400000|Izmir
Cairo|EGY|30.04|31.24|10000000|Cairo
Alexandria|EGY|31.20|29.92|5000000|Alexandria
Nairobi|KEN|-1.286|36.817|4400000|Nairobi
Mombasa|KEN|-4.04|39.67|1200000|Mombasa
Lagos|NGA|6.455|3.394|15000000|Lagos
Abuja|NGA|9.07|7.40|3000000|Federal Capital Territory
Kano|NGA|12.00|8.52|4000000|Kano
Addis Ababa|ETH|9.03|38.74|3500000|Addis Ababa
Kampala|UGA|0.347|32.58|1700000|Kampala
Dar es Salaam|TZA|-6.79|39.21|7000000|Dar es Salaam
Harare|ZWE|-17.83|31.05|1500000|Harare
Johannesburg|ZAF|-26.20|28.05|5600000|Gauteng
Cape Town|ZAF|-33.92|18.42|4600000|Western Cape
Khartoum|SDN|15.50|32.56|5000000|Khartoum
Tunis|TUN|36.81|10.18|2300000|Tunis
Algiers|DZA|36.75|3.06|3400000|Algiers
Casablanca|MAR|33.57|-7.59|3700000|Casablanca-Settat
Tehran|IRN|35.69|51.39|9000000|Tehran
Baghdad|IRQ|33.31|44.37|8000000|Baghdad
Karachi|PAK|24.86|67.01|16000000|Sindh
Lahore|PAK|31.55|74.34|13000000|Punjab
Islamabad|PAK|33.68|73.05|1200000|Islamabad
Delhi|IND|28.61|77.21|30000000|Delhi
Mumbai|IND|19.08|72.88|20000000|Maharashtra
Kolkata|IND|22.57|88.36|15000000|West Bengal
Bengaluru|IND|12.97|77.59|12000000|Karnataka
Chennai|IND|13.08|80.27|11000000|Tamil Nadu
Hyderabad|IND|17.39|78.49|10000000|Telangana
Dhaka|BGD|23.81|90.41|21000000|Dhaka
Yangon|MMR|16.87|96.20|5000000|Yangon
Bangkok|THA|13.75|100.50|10000000|Bangkok
Jakarta|IDN|-6.21|106.85|10000000|Jakarta
Manila|PHL|14.60|120.98|13000000|Metro Manila
Hanoi|VNM|21.03|105.85|8000000|Hanoi
Phnom Penh|KHM|11.56|104.92|2000000|Phnom Penh
Beijing|CHN|39.90|116.40|21000000|Beijing
Shanghai|CHN|31.23|121.47|24000000|Shanghai
Moscow|RUS|55.76|37.62|12000000|Moscow
Saint Petersburg|RUS|59.93|30.34|5000000|Saint Petersburg
Kyiv|UKR|50.45|30.52|3000000|Kyiv
Minsk|BLR|53.90|27.57|2000000|Minsk
Warsaw|POL|52.23|21.01|1800000|Mazovia
Budapest|HUN|47.50|19.04|1700000|Budapest
Belgrade|SRB|44.79|20.45|1400000|Belgrade
Tbilisi|GEO|41.72|44.79|1100000|Tbilisi
Berlin|DEU|52.52|13.40|3700000|Berlin
Munich|DEU|48.14|11.58|1500000|Bavaria
Paris|FRA|48.86|2.35|2100000|Ile-de-France
London|GBR|51.51|-0.13|9000000|England
Madrid|ESP|40.42|-3.70|3300000|Madrid
Barcelona|ESP|41.39|2.17|1600000|Catalonia
Rome|ITA|41.90|12.50|2800000|Lazio
New York|USA|40.71|-74.01|8400000|New York
Los Angeles|USA|34.05|-118.24|4000000|California
Chicago|USA|41.88|-87.63|2700000|Illinois
Houston|USA|29.76|-95.37|2300000|Texas
Toronto|CAN|43.65|-79.38|2900000|Ontario
Montreal|CAN|45.50|-73.57|1800000|Quebec
Vancouver|CAN|49.28|-123.12|700000|British Columbia
Ottawa|CAN|45.42|-75.70|1000000|Ontario
Mexico City|MEX|19.43|-99.13|9000000|Mexico City
Bogota|COL|4.71|-74.07|7400000|Bogota
Caracas|VEN|10.48|-66.90|2000000|Capital District
Lima|PER|-12.05|-77.04|9700000|Lima
Sao Paulo|BRA|-23.55|-46.63|12000000|Sao Paulo
Rio de Janeiro|BRA|-22.91|-43.17|6700000|Rio de Janeiro
Brasilia|BRA|-15.79|-47.88|3000000|Federal District
Buenos Aires|ARG|-34.60|-58.38|3000000|Buenos Aires
Santiago|CHL|-33.45|-70.67|5000000|Santiago Metropolitan
Port-au-Prince|HTI|18.54|-72.34|1000000|Ouest
Sydney|AUS|-33.87|151.21|5000000|New South Wales
Melbourne|AUS|-37.81|144.96|5000000|Victoria
Kabul|AFG|34.53|69.17|4400000|Kabul
Damascus|SYR|33.51|36.29|2500000|Damascus
Beirut|LBN|33.89|35.50|2400000|Beirut
Kinshasa|COD|-4.44|15.27|14000000|Kinshasa
Mogadishu|SOM|2.05|45.32|2600000|Banaadir
Luanda|AGO|-8.84|13.23|8000000|Luanda
Dakar|SEN|14.69|-17.45|3000000|Dakar
Accra|GHA|5.60|-0.19|2500000|Greater Accra
Abidjan|CIV|5.36|-4.01|5000000|Abidjan
Almaty|KAZ|43.24|76.89|2000000|Almaty
Tashkent|UZB|41.30|69.24|2500000|Tashkent
Baku|AZE|40.41|49.87|2300000|Baku
Yerevan|ARM|40.18|44.51|1100000|Yerevan
Riyadh|SAU|24.71|46.68|7000000|Riyadh
Tripoli|LBY|32.89|13.19|1100000|Tripoli
Sanaa|YEM|15.35|44.21|3000000|Amanat Al Asimah
Seoul|KOR|37.57|126.98|9700000|Seoul
Tokyo|JPN|35.68|139.69|14000000|Tokyo
Taipei|TWN|25.03|121.57|2600000|Taipei""".splitlines()


def main(out):
    cities = []
    for i, line in enumerate(ROWS):
        n, c, la, lo, p, a1n = line.split("|")
        cities.append({"id": f"c:seed{i:03d}", "n": n, "c": c, "lat": float(la), "lng": float(lo), "p": int(p),
                       "a1": "".join(ch for ch in a1n if ch.isalnum())[:12].upper(), "a1n": a1n})
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"v": 1, "source": "seed (hand-made, approximate)", "places": geo.assemble(cities)}, f, ensure_ascii=False, separators=(",", ":"))
    print("wrote", out, len(cities), "cities")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "gazetteer_seed.json"))
