# Districts and region-administered cities; free-text fallback for localities.
REGIONS={
'Toshkent shahri':'Bektemir|Chilonzor|Mirobod|Mirzo Ulug‘bek|Olmazor|Sergeli|Shayxontohur|Uchtepa|Yakkasaroy|Yangihayot|Yashnobod|Yunusobod',
'Toshkent viloyati':'Angren shahri|Bekobod shahri|Chirchiq shahri|Nurafshon shahri|Olmaliq shahri|Ohangaron shahri|Yangiyo‘l shahri|Bekobod|Bo‘ka|Bo‘stonliq|Chinoz|Qibray|Ohangaron|Oqqo‘rg‘on|Parkent|Piskent|Quyi Chirchiq|O‘rta Chirchiq|Toshkent|Yangiyo‘l|Yuqori Chirchiq|Zangiota',
'Surxondaryo':'Termiz shahri|Angor|Bandixon|Boysun|Denov|Jarqo‘rg‘on|Qiziriq|Qumqo‘rg‘on|Muzrabot|Oltinsoy|Sariosiyo|Sherobod|Sho‘rchi|Termiz|Uzun',
'Samarqand':'Samarqand shahri|Kattaqo‘rg‘on shahri|Bulung‘ur|Ishtixon|Jomboy|Kattaqo‘rg‘on|Narpay|Nurobod|Oqdaryo|Paxtachi|Payariq|Pastdarg‘om|Qo‘shrabot|Samarqand|Toyloq|Urgut',
'Qashqadaryo':'Qarshi shahri|Shahrisabz shahri|Chiroqchi|Dehqonobod|G‘uzor|Kasbi|Kitob|Ko‘kdala|Koson|Mirishkor|Muborak|Nishon|Qamashi|Qarshi|Shahrisabz|Yakkabog‘',
'Buxoro':'Buxoro shahri|Kogon shahri|Buxoro|G‘ijduvon|Jondor|Kogon|Olot|Peshku|Qorako‘l|Qorovulbozor|Romitan|Shofirkon|Vobkent',
'Andijon':'Andijon shahri|Xonobod shahri|Andijon|Asaka|Baliqchi|Bo‘ston|Buloqboshi|Izboskan|Jalaquduq|Xo‘jaobod|Qo‘rg‘ontepa|Marhamat|Oltinko‘l|Paxtaobod|Shahrixon|Ulug‘nor',
'Farg‘ona':'Farg‘ona shahri|Marg‘ilon shahri|Qo‘qon shahri|Quvasoy shahri|Oltiariq|Bag‘dod|Beshariq|Buvayda|Dang‘ara|Farg‘ona|Furqat|O‘zbekiston|Qo‘shtepa|Quva|Rishton|So‘x|Toshloq|Uchko‘prik|Yozyovon',
'Namangan':'Namangan shahri|Davlatobod|Yangi Namangan|Chortoq|Chust|Kosonsoy|Mingbuloq|Namangan|Norin|Pop|To‘raqo‘rg‘on|Uchqo‘rg‘on|Uychi|Yangiqo‘rg‘on',
'Navoiy':'Navoiy shahri|Zarafshon shahri|G‘ozg‘on shahri|Karmana|Konimex|Navbahor|Nurota|Qiziltepa|Tomdi|Uchquduq|Xatirchi',
'Jizzax':'Jizzax shahri|Arnasoy|Baxmal|Do‘stlik|Forish|G‘allaorol|Mirzacho‘l|Paxtakor|Sharof Rashidov|Yangiobod|Zafarobod|Zarbdor|Zomin',
'Sirdaryo':'Guliston shahri|Shirin shahri|Yangiyer shahri|Boyovut|Guliston|Mirzaobod|Oqoltin|Sardoba|Sayxunobod|Sirdaryo|Xovos',
'Xorazm':'Urganch shahri|Xiva shahri|Bog‘ot|Gurlan|Hazorasp|Xiva|Xonqa|Qo‘shko‘pir|Shovot|Tuproqqal’a|Urganch|Yangiariq|Yangibozor',
'Qoraqalpog‘iston':'Nukus shahri|Amudaryo|Beruniy|Bo‘zatov|Chimboy|Ellikqal’a|Kegeyli|Mo‘ynoq|Nukus|Qanliko‘l|Qo‘ng‘irot|Qorao‘zak|Shumanay|Taxtako‘pir|Taxiatosh|To‘rtko‘l|Xo‘jayli'
}
REGIONS={k:v.split('|') for k,v in REGIONS.items()}
CATEGORIES=['Oziq-ovqat do‘koni','Kiyim-kechak','Mebel','Qurilish mollari','Restoran / kafe','Ta’lim','Avtoservis','Elektronika','Ishlab chiqarish','Xizmat ko‘rsatish','Boshqa']
FORMATS=['Stories','Reels','Post','Joyiga borib reklama','Hamkorlik']
