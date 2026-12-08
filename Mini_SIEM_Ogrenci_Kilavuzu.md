# Mini SIEM — Wireshark ve TShark Öğrenci Laboratuvarı

**Ders:** Siber Güvenlik | **Süre:** 60–90 dakika | **Platform:** Windows 10/11 ve Ubuntu Linux

## 1. Amaç

Wireshark ile yakalanan paketleri Python tabanlı Mini SIEM ile analiz etmek, güvenlik alarmlarını doğrulamak ve yanlış alarm kavramını öğrenmek. Bu uygulama tam kapsamlı SIEM değil, kural tabanlı ağ tespit motorudur.

## 2. Gereksinimler ve çalışma kuralları

- Python 3, Wireshark ve TShark.
- Öğretim elemanının verdiği `mini_siem.py` dosyası (önceki derste paylaşılan kod).
- Yalnızca kendi bilgisayarınızın izinli trafiğini veya öğretim elemanının sağladığı PCAP dosyasını inceleyiniz.
- Saldırı, flood, port taraması veya ARP spoofing gerçekleştirmeyiniz. Firewall ayarlarını değiştirmeyiniz.
- Paket kayıtları kişisel veri içerebilir; yalnızca gerekli test trafiğini kaydediniz ve izinsiz paylaşmayınız.

## 3. Kurulum kontrolü

### Windows — PowerShell

```powershell
python --version
& "C:\Program Files\Wireshark\tshark.exe" -v
& "C:\Program Files\Wireshark\tshark.exe" -D
```

Python komutu bulunamazsa `py --version` deneyiniz. Wireshark kurulumu sırasında TShark bileşeni seçilmiş olmalıdır. Canlı yakalama için Npcap ve gerekli izinler gerekir.

### Ubuntu — Terminal

```bash
python3 --version
tshark -v
tshark -D
```

TShark yoksa öğretim elemanı veya sistem yöneticisi kurabilir:

```bash
sudo apt install tshark
```

Canlı yakalama izni yoksa PCAP analizine geçiniz. Yetki kısıtlamalarını aşmaya çalışmayınız.

## 4. Deney 1 — Wireshark ile paket yakalama (10 puan)

1. Wireshark'ı açınız ve kendi aktif Ethernet/Wi-Fi arayüzünüzü seçiniz.
2. Capture işlemini başlatınız.
3. İzinli normal internet kullanımından 30–60 saniyelik trafik oluşturunuz. Örneğin bir eğitim sitesini açınız.
4. Capture işlemini durdurunuz.
5. File → Save As ile `trafik.pcapng` adıyla kaydediniz.
6. Dosyayı `mini_siem.py` ile aynı klasöre koyunuz.

Yakalama mümkün değilse öğretim elemanının verdiği PCAP/PCAPNG dosyasını kullanınız.

**Görev:** Arayüz adını, toplam paket sayısını ve gözlemlediğiniz üç protokolü kaydediniz.

## 5. Deney 2 — PCAP analizi (15 puan)

Terminali dosyaların bulunduğu klasörde açınız.

Windows:

```powershell
python mini_siem.py --pcap trafik.pcapng
```

Ubuntu:

```bash
python3 mini_siem.py --pcap trafik.pcapng
```

Program paketleri TShark üzerinden okuyarak kuralları uygular. Alarm oluşursa `siem_alerts.log` dosyasına ekler. Analiz sonunda toplam paket, alarm ve bilinen ARP IP sayısı gösterilir.

Örnek çıktı (temsili):

```text
[LOW] PLAINTEXT_HTTP | SRC=192.168.1.15 | Method=GET
Total Packets : 500
Total Alerts  : 1
Known ARP IPs : 4
```

Alarm çıkmaması mümkündür; bu, ağın kesinlikle güvenli olduğunu göstermez. Log dosyası yalnızca alarm oluştuğunda yaratılır ve önceki çalıştırmaların kayıtlarını da içerebilir. Her deney öncesinde mevcut logu farklı bir adla saklayınız.

**Görev:** Toplam paket ve alarm sayısını raporlayınız. Bir alarm varsa zamanını, kaynağını ve açıklamasını kaydediniz.

## 6. Deney 3 — Canlı analiz (10 puan)

TShark arayüz listesinden kendi arayüzünüzü seçiniz.

Windows (1 örnek arayüz numarasıdır):

```powershell
python mini_siem.py --interface 1
```

Ubuntu (eno1 örnek arayüz adıdır):

```bash
python3 mini_siem.py --interface eno1
```

Normal izinli trafik sırasında çıktıyı gözlemleyiniz. Ctrl+C ile durdurunuz. Wireshark aynı arayüzde ayrı bir yakalama yapabilir; program Wireshark GUI'nin belleğini doğrudan okumaz.

**Görev:** Canlı analiz ile kayıtlı dosya analizinin farkını açıklayınız. İzin yoksa aynı görevi PCAP üzerinden tamamlayıp sınırlamayı belirtiniz.

## 7. Deney 4 — Alarmların Wireshark ile doğrulanması (25 puan)

PCAP dosyasını Wireshark'ta açınız. Aşağıdaki ifadeleri Display Filter alanında ayrı ayrı deneyiniz.

| Alarm / gözlem | Wireshark filtresi | Yorum |
|---|---|---|
| ARP_MAPPING_CHANGE | `arp` | Aynı IP için farklı MAC eşleşmesi |
| BROADCAST_ACTIVITY | `eth.dst == ff:ff:ff:ff:ff:ff` | Broadcast yoğunluğu |
| ICMP_FLOOD_SUSPECT | `icmp` | ICMP yoğunluğu |
| SYN_FLOOD_SUSPECT | `tcp.flags.syn == 1 && tcp.flags.ack == 0` | İlk SYN paketleri |
| PORT_SCAN_SUSPECT | `tcp.flags.syn == 1 && tcp.flags.ack == 0` | Farklı hedef portlar |
| TCP_RESET_ACTIVITY | `tcp.flags.reset == 1` | RST yoğunluğu |
| DNS_FLOOD_SUSPECT | `dns.flags.response == 0` | DNS sorguları |
| LONG_DNS_QUERY | `dns.flags.response == 0` | Sorgu adı uzunluğu |
| PLAINTEXT_HTTP | `http.request` | Açık HTTP isteği |
| HTTP_FLOOD_SUSPECT | `http.request` | HTTP istek yoğunluğu |
| HTTP_AUTH_FAILURE | `http.response.code == 401` | Kimlik doğrulama yanıtları |
| IP_FRAGMENTATION | `ip.flags.mf == 1 || ip.frag_offset > 0` | IP parçalanması |

Örnek kaynak filtresi: `ip.src == 192.168.1.15 && icmp` (IP adresini kendi kaydınıza göre değiştiriniz). HTTP 401 için istemci adresi yanıt paketinin hedef IP adresidir.

**Görev:** En az üç protokolü inceleyiniz. Mevcut alarmlardan en az birini paket numarası, zaman ve ilgili başlık alanlarıyla doğrulayınız. Alarm yoksa ilgili filtrelerdeki normal paketleri inceleyip neden alarm oluşmadığını açıklayınız.

## 8. Deney 5 — Sliding Time Window ve eşik değerleri (20 puan)

Kodda `WINDOW = 10` son 10 saniyelik zaman penceresini belirtir. Eşikler kaynak bazında değerlendirilir; port taraması kuralı kaynak ve hedef çiftine göre farklı hedef portları sayar.

| Kural | Varsayılan eşik |
|---|---:|
| SYN | 50 |
| ICMP | 30 |
| DNS | 40 |
| HTTP | 50 |
| PORT_SCAN | 15 |
| RST | 30 |
| BROADCAST | 100 |
| HTTP_401 | 5 |

1. Aynı PCAP dosyasını varsayılan ayarlarla analiz ediniz.
2. Logu saklayınız. Kodun bir kopyasında eşikleri 3 olarak değiştiriniz ve tekrar analiz ediniz.
3. Eşikleri 100 olarak değiştirip aynı dosyayı tekrar analiz ediniz.
4. Son olarak varsayılan değerleri geri yükleyiniz.

ARP eşleşme değişimi, uzun DNS adı, açık HTTP ve IP parçalanması kuralları bu sayısal eşiklerden bağımsızdır. Program aynı alarmı aynı kaynak için 10 saniye içinde tekrar yazdırmaz; alarm sayısı paket sayısıyla aynı değildir.

| Deney | Paket sayısı | Alarm sayısı | Yorum |
|---|---:|---:|---|
| Varsayılan | | | |
| Düşük eşik | | | |
| Yüksek eşik | | | |

**Görev:** Eşik değişiminin False Positive ve False Negative üzerindeki olası etkisini açıklayınız. Gerçek saldırı etiketleri olmadan kesin FP/FN oranı hesaplanamayacağını unutmayınız.

## 9. Deney 6 — SOC analisti vaka raporu (20 puan)

Kendi analizinizden bir alarm veya normal trafik gözlemi seçiniz.

| Alan | Öğrenci bulgusu |
|---|---|
| Olay zamanı | |
| Kaynak/hedef IP | |
| Protokol ve OSI katmanı | |
| Alarm türü | |
| Wireshark paket numarası | |
| Gözlenen delil | |
| Alternatif normal açıklama | |
| Risk değerlendirmesi | |
| Önerilen müdahale | |

Alarmın kesin saldırı kanıtı olmadığını dikkate alınız. Örneğin MAC değişimi DHCP veya ağ cihazı değişiminden, yüksek SYN sayısı normal bağlantı yoğunluğundan kaynaklanabilir.

## 10. Değerlendirme soruları

1. Wireshark ile Mini SIEM arasındaki fark nedir?
2. TShark ne işe yarar?
3. Sliding Time Window neden kullanılır?
4. SYN ve ACK bayraklarının anlamı nedir?
5. ARP eşleşme değişimi kesin saldırı kanıtı mıdır?
6. HTTP 401 yanıtı neden tek başına saldırı göstergesi değildir?
7. HTTPS içindeki HTTP istekleri neden normal yakalamada okunamaz?
8. Eşik değerinin düşürülmesi hangi riski artırır?
9. SIEM, IDS ve SOC arasındaki fark nedir?
10. Bir alarmı doğrulamak için hangi ek deliller gerekir?

## 11. Sorun giderme

| Sorun | Çözüm |
|---|---|
| TShark bulunamadı | Kurulum yolunu ve TShark bileşenini kontrol ediniz. |
| Permission denied | Yetkili PCAP dosyasıyla çevrimdışı analiz yapınız. |
| Dosya bulunamadı | Terminal klasörünü ve dosya adını kontrol ediniz. Boşluklu yolları tırnak içine alınız. |
| Alarm yok | Paket türlerini, eşikleri ve yakalama süresini kontrol ediniz. |
| HTTP/DNS görünmüyor | HTTPS, QUIC, DoH veya önbellek kullanımı söz konusu olabilir. |
| Başka bilgisayarların trafiği görünmüyor | Switch ve ağ izolasyonu nedeniyle bu normal olabilir. |

## 12. Teslim ve puanlama

- Deney 1: 10 puan
- Deney 2: 15 puan
- Deney 3: 10 puan
- Deney 4: 25 puan
- Deney 5: 20 puan
- Deney 6: 20 puan
- **Toplam: 100 puan**

Rapor, ekran görüntüleri, eşik karşılaştırma tablosu ve değerlendirme sorularının cevaplarını teslim ediniz. Alarm logunu yalnızca kişisel/hassas veri içermediğinden emin olduktan sonra ekleyiniz. Ham PCAP dosyasını ancak öğretim elemanı açıkça isterse ve paylaşım yetkisi varsa teslim ediniz.

## 13. Uygulamanın sınırlamaları

Bu kılavuz önceki derste verilen Mini SIEM koduna göre hazırlanmıştır. Kod IPv4 ağırlıklıdır; IPv6, FTP/Telnet otomatik alarmı, TLS çözme, çoklu log korelasyonu ve otomatik müdahale içermez. Kurallar sezgiseldir; gerçek saldırı tespiti garantisi vermez. Laboratuvar bilgisayarlarında çalışma doğrulaması yapılmamıştır. Kılavuz Python kaynak dosyasını veya örnek PCAP dosyasını içermez.
