# Siber Güvenlik Web Laboratuvarı Öğrenci Kullanım Kılavuzu

## 1. Kılavuzun amacı

Bu kılavuz, Django ile hazırlanmış `siber_app` eğitim uygulamasındaki güvenlik açıklıklarını kontrollü biçimde test etmeyi öğretir. Laboratuvarda şu konular incelenir:

1. SQL Injection
2. Reflected Cross-Site Scripting (XSS)
3. Cross-Site Request Forgery (CSRF)
4. Session yönetimi ve sabit admin girişi
5. Insecure Direct Object Reference (IDOR)
6. Clickjacking
7. DEBUG bilgi sızması
8. ALLOWED_HOSTS yapılandırması

Her deneyde önce normal davranış gözlemlenecek, ardından kontrollü test yapılacak, ilgili kod satırı bulunacak ve savunma yöntemi tartışılacaktır.

> **Yetki ve kapsam:** Deneyleri yalnızca öğretim elemanının sağladığı izole laboratuvar uygulamasında gerçekleştirin. Başka web sitelerinde, üniversitenin gerçek sistemlerinde veya size ait olmayan sunucularda denemeyin. Gerçek kullanıcı, gerçek e-posta ve gerçek parola kullanmayın.

## 2. Laboratuvar bilgileri

Bu kılavuzda aşağıdaki örnek yapı kullanılmıştır:

| Bileşen | Örnek değer |
|---|---|
| Sunucu IP adresi | `192.168.100.12` |
| Django portu | `8000` |
| Öğrenci bilgisayarı | `192.168.100.11` |
| Ana adres | `http://192.168.100.12:8000/` |

Öğretim elemanının verdiği IP adresi farklıysa bütün adreslerde `192.168.100.12` yerine gerçek laboratuvar IP adresini kullanın.

## 3. Deney öncesi hazırlık

### 3.1. Sunucuyu çalıştırma

Windows PowerShell:

```powershell
cd C:\pylab
.\.venv\Scripts\Activate.ps1
py manage.py runserver 0.0.0.0:8000
```

Ubuntu veya Linux:

```bash
cd ~/pylab
source .venv/bin/activate
python manage.py runserver 0.0.0.0:8000
```

Beklenen çıktı:

```text
Starting development server at http://0.0.0.0:8000/
```

### 3.2. Bağlantıyı kontrol etme

Windows:

```powershell
ping 192.168.100.12
Test-NetConnection 192.168.100.12 -Port 8000
```

Linux:

```bash
ping -c 2 192.168.100.12
curl -I http://192.168.100.12:8000/
```

Tarayıcıda şu adresi açın:

```text
http://192.168.100.12:8000/
```

### 3.3. Tarayıcı geliştirici araçları

Firefox veya Chrome'da `F12` tuşuna basın. Şu bölümler kullanılacaktır:

- **Network:** HTTP istekleri, cevaplar ve durum kodları
- **Inspector veya Elements:** Oluşturulan HTML ve DOM yapısı
- **Console:** JavaScript sonuçları ve hataları
- **Storage veya Application:** Cookie ve session bilgileri

### 3.4. Wireshark

Temel filtre:

```text
ip.addr == 192.168.100.12 && tcp.port == 8000
```

Yalnızca HTTP:

```text
http && ip.addr == 192.168.100.12
```

GET ve POST ayrımı:

```text
http.request.method == "GET"
```

```text
http.request.method == "POST"
```

## 4. Deney 1 SQL Injection

### 4.1. Amaç

Kullanıcı girdisinin SQL sorgusuna doğrudan eklenmesi durumunda sorgunun mantığının değiştirilebildiğini görmek.

### 4.2. Normal test

Önce var olan bir laboratuvar kullanıcısını sorgulayın:

```text
http://192.168.100.12:8000/sql/?username=admin
```

Ardından var olmayan kullanıcıyı deneyin:

```text
http://192.168.100.12:8000/sql/?username=olmayan
```

Beklenen sonuç:

```text
Sonuç: None
```

### 4.3. Kontrollü açıklık testi

Form alanına şunu yazın:

```text
' OR '1'='1
```

URL kodlanmış biçimi:

```text
http://192.168.100.12:8000/sql/?username=%27%20OR%20%271%27%3D%271
```

Belirli bir kullanıcı adı verilmediği hâlde kayıt dönüyorsa sorgu mantığı kullanıcı girdisiyle değiştirilmiştir.

### 4.4. Kodda incelenecek bölüm

```python
cursor.execute(
    f"SELECT * FROM auth_user WHERE username = '{username}'"
)
```

F-string nedeniyle kullanıcı girdisi SQL komutunun parçası hâline gelmektedir.

### 4.5. Wireshark filtresi

```text
http.request.uri contains "sql"
```

Paket ayrıntısında `Hypertext Transfer Protocol > Request URI` alanını inceleyin.

### 4.6. Başarı ölçütü

- Var olan kullanıcı kayıt döndürdü.
- Olmayan kullanıcı `None` döndürdü.
- Mantıksal SQL girdisi belirli bir kullanıcı adı olmadan kayıt döndürdü.

### 4.7. Ana OSI katmanı

**Katman 7 – Uygulama Katmanı.** IP ve TCP paketleri geçerlidir; hata SQL sorgusunu oluşturan uygulama kodundadır.

## 5. Deney 2 Reflected XSS

### 5.1. Amaç

Kullanıcı girdisinin güvenli biçimde kodlanmadan HTML cevabına eklenmesi sonucunda tarayıcının girdiyi HTML veya JavaScript olarak yorumlayabildiğini görmek.

### 5.2. Normal test

```text
http://192.168.100.12:8000/xss/?comment=Merhaba
```

### 5.3. HTML yorumlama testi

Form alanına:

```html
<b>Kalın yazı</b>
```

yazın. Yazı kalın görünüyorsa girdi metin olarak kodlanmamış, HTML olarak yorumlanmıştır.

### 5.4. JavaScript testi

Yalnızca laboratuvarda şu zararsız uyarı örneğini kullanın:

```html
<script>alert('XSS Testi')</script>
```

Beklenen sonuç `XSS Testi` yazan bir uyarı penceresidir.

### 5.5. Geliştirici araçları

```text
F12 → Network → /xss/ → Response
```

Gönderdiğiniz `<script>` etiketinin cevap içinde kodlanmadan bulunduğunu kontrol edin. `Elements` bölümünde oluşan DOM yapısını inceleyin.

### 5.6. Kodda incelenecek bölüm

```python
return HttpResponse(
    f"<h3>Yorum:</h3><p>{comment}</p>"
)
```

### 5.7. Wireshark filtresi

```text
http.request.uri contains "xss"
```

veya:

```text
http contains "XSS"
```

### 5.8. Başarı ölçütü

- Normal metin görüntülendi.
- HTML etiketi tarayıcı tarafından yorumlandı.
- Zararsız JavaScript uyarısı çalıştı.
- Girdi HTTP cevabında kodlanmadan görüldü.

### 5.9. Ana OSI katmanı

**Katman 7.** HTML, JavaScript ve HTTP uygulama verisidir. Karakter kodlama nedeniyle Katman 6 ile ikincil ilişki kurulabilir.

## 6. Deney 3 CSRF

### 6.1. Amaç

Başka bir HTML sayfasının savunmasız uygulamaya CSRF token olmadan POST isteği gönderebildiğini görmek.

### 6.2. Normal form

```text
http://192.168.100.12:8000/csrf/
```

Formdaki `Gönder` düğmesine basın. Beklenen cevap:

```text
CSRF korumasız POST alındı
```

### 6.3. Harici test sayfası

Öğrenci bilgisayarında `csrf_test.html` oluşturun:

```html
<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <title>CSRF Laboratuvarı</title>
</head>
<body>
    <h2>Harici test sayfası</h2>
    <form action="http://192.168.100.12:8000/csrf/" method="POST">
        <input type="hidden" name="test" value="harici_istek">
        <button type="submit">Laboratuvar isteğini gönder</button>
    </form>
</body>
</html>
```

Dosyayı tarayıcıyla açın ve düğmeye basın. CSRF token olmadığı hâlde POST kabul edilirse koruma devre dışıdır.

### 6.4. Kodda incelenecek bölüm

```python
@csrf_exempt
def csrf_vulnerable(request):
```

### 6.5. Wireshark filtresi

```text
http.request.method == "POST" && tcp.port == 8000
```

### 6.6. Başarı ölçütü

- Uygulamanın kendi formu POST gönderdi.
- Harici HTML dosyasındaki form POST gönderdi.
- CSRF token olmadığı hâlde `403 Forbidden` alınmadı.

### 6.7. Deneyin sınırı

Mevcut demo yalnızca mesaj döndürür; veritabanında önemli bir değişiklik yapmaz. Bu nedenle deney CSRF mekanizmasını gösterir fakat gerçek bir hesap veya para işlemi gerçekleştirmez.

### 6.8. Ana OSI katmanı

**Katman 7.** Açık, HTTP isteğinin uygulama tarafından kullanıcı iradesiyle ilişkilendirilememesidir.

## 7. Deney 4 IDOR

### 7.1. Amaç

URL'deki nesne kimliği değiştirilerek başka kullanıcılara ait bilgilere erişilebildiğini görmek.

### 7.2. Test adımları

Sırayla şu adresleri açın:

```text
http://192.168.100.12:8000/idor/?user_id=1
```

```text
http://192.168.100.12:8000/idor/?user_id=2
```

```text
http://192.168.100.12:8000/idor/?user_id=3
```

Herhangi bir giriş ve nesne sahipliği kontrolü olmadan farklı kullanıcıların adı ve e-postası görüntüleniyorsa IDOR doğrulanmıştır.

### 7.3. Sınır testleri

```text
http://192.168.100.12:8000/idor/?user_id=abc
```

```text
http://192.168.100.12:8000/idor/?user_id=9999
```

`abc` için geçersiz ID, bulunmayan sayı için kullanıcı bulunamadı cevabı beklenir. Bu kontroller yetkilendirme sağlamaz; yalnızca girdi biçimini ve kaydın varlığını denetler.

### 7.4. Kodda incelenecek bölüm

```python
user = User.objects.get(id=int(user_id))
```

Kod `request.user` ile istenen nesnenin sahibini karşılaştırmamaktadır.

### 7.5. Wireshark filtresi

```text
http.request.uri contains "idor"
```

### 7.6. Başarı ölçütü

- Oturum açmadan kullanıcı bilgisi görüldü.
- Yalnızca ID değiştirilerek başka kullanıcı kaydı alındı.
- Nesne seviyesinde yetki kontrolü yapılmadığı gösterildi.

### 7.7. Ana OSI katmanı

**Katman 7.** Bu bir nesne seviyesinde yetkilendirme hatasıdır.

## 8. Deney 5 Clickjacking

### 8.1. Amaç

Hedef uygulama sayfasının başka bir HTML sayfasında iframe içinde açılabildiğini görmek.

### 8.2. Hedef sayfa

```text
http://192.168.100.12:8000/clickjacking/
```

### 8.3. Iframe test sayfası

Öğrenci bilgisayarında `clickjacking_test.html` oluşturun:

```html
<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <title>Clickjacking Testi</title>
    <style>
        iframe {
            width: 800px;
            height: 400px;
            opacity: 0.40;
        }
    </style>
</head>
<body>
    <h2>Harici test sayfası</h2>
    <iframe src="http://192.168.100.12:8000/clickjacking/"></iframe>
</body>
</html>
```

Dosyayı tarayıcıda açın. Django sayfası iframe içinde görüntüleniyorsa çerçeveleme koruması kaldırılmıştır.

### 8.4. Geliştirici araçları

```text
F12 → Network → clickjacking/ → Response Headers
```

Şu başlıkları arayın:

```text
X-Frame-Options
Content-Security-Policy
```

### 8.5. Kodda incelenecek bölüm

```python
@xframe_options_exempt
def clickjacking_vulnerable(request):
```

### 8.6. Başarı ölçütü

- Hedef sayfa doğrudan açıldı.
- Aynı sayfa harici HTML içinde iframe olarak açıldı.
- Frame koruma başlıklarının uygun şekilde uygulanmadığı görüldü.

### 8.7. Ana OSI katmanı

**Katman 7.** Açık, HTTP cevap başlıkları ve tarayıcı arayüz politikalarıyla ilgilidir.

## 9. Deney 6 Session bölümü ve sabit admin girişi

### 9.1. Teknik uyarı

Uygulamadaki bölüm `Session Fixation` olarak adlandırılmıştır; ancak standart Django `login()` fonksiyonu başarılı giriş sırasında session anahtarını normalde yeniler. Bu nedenle mevcut kod gerçek session fixation açığını doğru şekilde göstermemektedir.

Bu deneyde gözlemlenecek asıl sorunlar şunlardır:

- `admin/admin` bilgilerinin kaynak kodda sabit bulunması
- URL'yi ziyaret eden kişinin parola girmeden admin hesabıyla oturum açabilmesi

### 9.2. Girişten önce cookie kontrolü

Tarayıcıda:

```text
F12 → Storage/Application → Cookies
```

Varsa girişten önceki `sessionid` değerini yalnızca laboratuvar raporunda son birkaç karakteri maskeleyerek not edin.

### 9.3. Session adresini açma

```text
http://192.168.100.12:8000/session/
```

Veritabanında `admin/admin` laboratuvar hesabı varsa otomatik giriş gerçekleşebilir.

### 9.4. Admin paneli kontrolü

```text
http://192.168.100.12:8000/admin/
```

Parola sorulmadan admin paneli açılırsa sabit kimlik bilgileriyle otomatik giriş doğrulanmıştır.

### 9.5. Session ID karşılaştırması

Girişten sonraki `sessionid` ile önceki değeri karşılaştırın. Standart Django davranışında girişten sonra session anahtarının değişmesi beklenir.

### 9.6. Kodda incelenecek bölüm

```python
user = authenticate(username='admin', password='admin')
```

### 9.7. Wireshark filtreleri

```text
http.cookie contains "sessionid"
```

```text
http.set_cookie contains "sessionid"
```

### 9.8. Raporda kullanılacak doğru ifade

> Uygulamada sabit `admin/admin` bilgileriyle otomatik giriş yapılabildiği gözlemlenmiştir. Django giriş sırasında session anahtarını yenilediği için mevcut kod gerçek session fixation açığını doğru biçimde oluşturmamaktadır.

### 9.9. Ana OSI katmanı

Web session uygulaması **Katman 7**'dedir. Oturum kavramı nedeniyle OSI Katman 5 ile kavramsal ilişki kurulabilir.

## 10. Deney 7 DEBUG bilgi sızması

### 10.1. Amaç

`DEBUG=True` olduğunda uygulama hatalarının iç teknik bilgileri kullanıcıya gösterip göstermediğini görmek.

### 10.2. Kontrollü hata

SQL sayfasına tek tırnak gönderin:

```text
http://192.168.100.12:8000/sql/?username=%27
```

Sorgu sözdizimi bozulursa Django ayrıntılı hata sayfası gösterebilir.

### 10.3. Not edilecek bilgi kategorileri

- Exception türü
- Dosya yolu
- Python kod satırları
- Django sürümü
- View fonksiyonunun adı
- İstek parametreleri
- Veritabanı hata mesajı

Gerçek gizli değerleri rapora kopyalamayın. Yalnızca görülen bilgi kategorilerini yazın.

### 10.4. Kodda incelenecek bölüm

```python
DEBUG = True
```

### 10.5. Başarı ölçütü

Normal bir kullanıcıya verilmemesi gereken uygulama içi teknik bilgiler hata sayfasında görüntülendi.

### 10.6. Ana OSI katmanı

**Katman 7.** Bu bir uygulama yapılandırması ve bilgi sızması problemidir.

## 11. Deney 8 ALLOWED_HOSTS

### 11.1. Amaç

Uygulamanın beklenmeyen Host başlıklarını kabul edip etmediğini görmek.

Windows PowerShell:

```powershell
curl.exe -H "Host: sahte.lab.local" http://192.168.100.12:8000/
```

Linux:

```bash
curl -H "Host: sahte.lab.local" http://192.168.100.12:8000/
```

İstek kabul ediliyor ve `DisallowedHost` hatası oluşmuyorsa tüm Host değerleri kabul edilmektedir.

### 11.2. Kodda incelenecek bölüm

```python
ALLOWED_HOSTS = ['*']
```

### 11.3. Başarı ölçütü

Normal alan adı olmayan `sahte.lab.local` Host başlığıyla uygulamadan cevap alındı.

### 11.4. Ana OSI katmanı

**Katman 7.** Host, HTTP istek başlığıdır.

## 12. Wireshark ile OSI katmanlarını inceleme

Deneylerden birine ait HTTP paketini seçin ve aşağıdaki bölümleri genişletin.

### Katman 2 Veri Bağlantı

```text
Ethernet II
```

İncelenecek alanlar:

- Source MAC Address
- Destination MAC Address
- EtherType

### Katman 3 Ağ

```text
Internet Protocol Version 4
```

İncelenecek alanlar:

- Source IP
- Destination IP
- TTL
- Protocol: TCP

### Katman 4 Taşıma

```text
Transmission Control Protocol
```

İncelenecek alanlar:

- Source Port
- Destination Port: 8000
- Sequence Number
- Acknowledgment Number
- TCP Flags

### Katman 7 Uygulama

```text
Hypertext Transfer Protocol
```

İncelenecek alanlar:

- GET veya POST
- Request URI
- Host
- Cookie
- Form verisi
- HTTP durum kodu
- Response body

Öğrencinin ulaşması gereken temel sonuç:

> Ethernet, IP ve TCP katmanları isteği doğru biçimde taşımaktadır. Bu laboratuvardaki açıklıklar, HTTP girdilerinin ve uygulama yetkilendirmesinin hatalı işlenmesi nedeniyle ağırlıklı olarak OSI Katman 7'de oluşmaktadır.

## 13. Deney sonuç tablosu

| Deney | Normal giriş | Kontrollü test | Beklenen gözlem | OSI |
|---|---|---|---|---:|
| SQL Injection | `admin` | `' OR '1'='1` | Belirli kullanıcı adı olmadan kayıt | 7 |
| XSS | `Merhaba` | Zararsız script uyarısı | JavaScript çalışır | 7 |
| CSRF | Uygulamanın formu | Harici HTML formu | Tokensız POST kabul edilir | 7 |
| IDOR | `user_id=1` | `user_id=2` | Başka kullanıcı bilgisi görünür | 7 |
| Clickjacking | Doğrudan sayfa | Iframe içinden sayfa | Sayfa iframe içinde açılır | 7 |
| Session | Normal oturum | `/session/` ziyareti | Sabit admin ile otomatik giriş | 7 ve kavramsal 5 |
| DEBUG | Normal istek | Kontrollü hatalı sorgu | Teknik hata bilgileri görünür | 7 |
| ALLOWED_HOSTS | Normal Host | Sahte Host | İstek kabul edilir | 7 |

## 14. Öğrenci deney raporu şablonu

Her deney için aşağıdaki başlıkları doldurun:

```text
Öğrencinin adı ve numarası:
Deney tarihi:
Açığın adı:
Test edilen URL:
Normal girdi:
Kontrollü test girdisi:
Normal sonuç:
Açık bulunduğunda gözlenen sonuç:
HTTP metodu:
HTTP durum kodu:
İlgili kaynak kod satırı:
Wireshark filtresi:
İlgili OSI katmanı:
Açığın oluşma nedeni:
Olası güvenlik etkisi:
Önerilen savunma yöntemi:
Düzeltme sonrası tekrar test sonucu:
```

## 15. Öğrenmenin tamamlanması

Bir deney yalnızca açıklığı çalıştırmakla tamamlanmış sayılmaz. Öğrenci şu üç aşamayı göstermelidir:

1. **Normal durum:** Uygulamanın normal girdiye verdiği cevap.
2. **Açık durum:** Kontrollü test girdisinin sonucu nasıl değiştirdiği.
3. **Düzeltilmiş durum:** Savunma uygulandıktan sonra aynı testin artık başarılı olmaması.

Örnek değerlendirme:

```text
XSS önce: Normal yorum görüntülendi.
XSS açıkken: Script uyarısı çalıştı.
XSS düzeltildikten sonra: Script çalışmadı ve metin olarak görüntülendi.
```

```text
SQL Injection önce: Yalnızca doğru kullanıcı bulundu.
SQL Injection açıkken: Mantıksal ifade kayıt döndürdü.
SQL Injection düzeltildikten sonra: Girdi sıradan kullanıcı adı olarak işlendi.
```

```text
CSRF açıkken: Harici formdan gelen tokensız POST kabul edildi.
CSRF düzeltildikten sonra: Aynı istek 403 Forbidden ile reddedildi.
```

```text
IDOR açıkken: ID değiştirilerek başka kullanıcı görüntülendi.
IDOR düzeltildikten sonra: Yetkisiz nesne isteği 403 veya 404 döndürdü.
```

```text
Clickjacking açıkken: Sayfa iframe içinde açıldı.
Clickjacking düzeltildikten sonra: Tarayıcı sayfanın iframe içinde açılmasını engelledi.
```

## 16. Deney sonrası kontrol listesi

- [ ] Yalnızca laboratuvar IP adresi test edildi.
- [ ] Gerçek kullanıcı bilgisi kullanılmadı.
- [ ] Her deneyde normal ve açıklıktan etkilenen sonuç karşılaştırıldı.
- [ ] Tarayıcı geliştirici araçlarından ekran görüntüsü alındı.
- [ ] En az bir deney Wireshark ile incelendi.
- [ ] Açığın oluştuğu kaynak kod satırı bulundu.
- [ ] Açığın OSI katmanı belirtildi.
- [ ] Savunma yöntemi açıklandı.
- [ ] Mevcut session örneğinin gerçek session fixation olmadığı doğru ifade edildi.
- [ ] Öğrenci deney raporu tamamlandı.

