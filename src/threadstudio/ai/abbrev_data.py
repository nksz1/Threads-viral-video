"""Dữ liệu từ điển viết tắt mở rộng. Mỗi dòng: nhiều cặp 'viết_tắt=đọc_thành' ngăn cách bằng '|'.
Khoá viết thường; so khớp không phân biệt hoa/thường (xem abbrev.py cho quy tắc với chữ IN HOA).

Port từ tool Threads Video Maker (user share, threads-video-maker/tvm/abbrev_data.py).
"""

_RAW = """
# ---- phủ định, ngữ khí, chat
kô=không|khg=không|khôg=không|hk=không|hem=không|hong=không|hổng=không|hơng=không|đx=được|dị=vậy|dzậy=vậy|dzạy=vậy
zạ=vậy|dzô=vô|zô=vô|dzui=vui|zui=vui|zì=gì|dzì=gì|jz=gì vậy|jzậy=gì vậy|roài=rồi|ròi=rồi|oy=rồi|iu=yêu|iuu=yêu
mik=mình|mìk=mình|mjnh=mình|mih=mình|bik=biết|bít=biết|bjt=biết|bjk=biết|thix=thích|thík=thích|thik=thích|thjk=thích
cmơn=cảm ơn|camon=cảm ơn|thx=cảm ơn|thks=cảm ơn|tkiu=cảm ơn|đag=đang|dag=đang|đg=đang|dg=đang|lm=làm|lun=luôn
lũn=luôn|nx=nữa|nxa=nữa|nhìu=nhiều|nhiu=nhiêu|bnhiu=bao nhiêu|bnh=bao nhiêu|ns=nói|nch=nói chuyện|ngk=người khác
ngkhac=người khác|trk=trước|vc=vợ chồng|ngmai=ngày mai|nmai=ngày mai|hqa=hôm qua|mng=mọi người|mnguoi=mọi người
m.n=mọi người|a/e=anh em|ace=anh chị em|a/c=anh chị|c/e=chị em|bm=bố mẹ|cđm=cộng đồng mạng|cdm=cộng đồng mạng
cđ=cộng đồng|ukm=ừm|um=ừm|umm=ừm|uhm=ừm|uh=ừ|uk=ừ|hix=híc|hic=híc|huhu=hu hu|hjhj=hi hi|hjhjhj=hi hi|hihihi=hi hi
hehe=he he|hehehe=he he|kk=ha ha|kkk=ha ha|kkkk=ha ha|hhh=ha ha|hhhh=ha ha|haha=ha ha|hahaha=ha ha ha
hahahaha=ha ha ha|omg=ô em gi|btw=nhân tiện|fyi=để bạn biết|asap=càng sớm càng tốt|ps=tái bút|p/s=tái bút
v.v=vân vân|vv=vân vân|vvv=vân vân|etc=vân vân|vdu=ví dụ|okay=ô kê|oki=ô kê|byebye=bai bai|sry=xin lỗi
plss=làm ơn|trl=trả lời|gato=ghen ăn tức ở|ntnao=như thế nào|bnhieu=bao nhiêu|đkm=đúng không
# ---- thông tin liên lạc, giao dịch
đthoại=điện thoại|dđ=di động|đtdđ=điện thoại di động|stk=số tài khoản|ctk=chủ tài khoản|mst=mã số thuế
hsd=hạn sử dụng|nsx=ngày sản xuất|nxb=nhà xuất bản|ncc=nhà cung cấp|kq=kết quả|yc=yêu cầu|ycầu=yêu cầu
ttin=thông tin|thtin=thông tin|lh=liên hệ|lhe=liên hệ|tgian=thời gian|đ/c=địa chỉ|đ.c=địa chỉ|đchi=địa chỉ
đ.chỉ=địa chỉ|usd=đô la mỹ|vat=vát|cmnd=chứng minh nhân dân|cccd=căn cước công dân|sl=số lượng|slg=số lượng
gtri=giá trị|ql=quản lý|qlý=quản lý|qtrong=quan trọng|qtr=quan trọng|qtam=quan tâm
# ---- công việc, kinh doanh
hđ=hợp đồng|hđlđ=hợp đồng lao động|bhxh=bảo hiểm xã hội|bhyt=bảo hiểm y tế|bhtn=bảo hiểm thất nghiệp|lđ=lao động
td=tuyển dụng|pv=phỏng vấn|ứv=ứng viên|nvbh=nhân viên bán hàng|nvkd=nhân viên kinh doanh|nvvp=nhân viên văn phòng
nvyt=nhân viên y tế|tgđ=tổng giám đốc|pgđ=phó giám đốc|trp=trưởng phòng|kd=kinh doanh|sx=sản xuất|dv=dịch vụ
dn=doanh nghiệp|dt=doanh thu|ln=lợi nhuận|vp=văn phòng|vpp=văn phòng phẩm|nh=ngân hàng|ct=công ty|tnhh=trách nhiệm hữu hạn
gpkd=giấy phép kinh doanh|btc=ban tổ chức|bgk=ban giám khảo|bgh=ban giám hiệu|bqt=ban quản trị|bql=ban quản lý
cskh=chăm sóc khách hàng|gđ=giám đốc|ceo=xi i ô|cfo=xi ép ô|cto=xi ti ô|kpi=kây pi ai|okr=ô kây a|cod=xi ô đi
ot=ô ti|pr=pi a|hr=ếch a|seo=ét i ô|vip=víp
# ---- giáo dục, nghề nghiệp
hsg=học sinh giỏi|đhqg=đại học quốc gia|đhbk=đại học bách khoa|thptqg=trung học phổ thông quốc gia
gvcn=giáo viên chủ nhiệm|gvbm=giáo viên bộ môn|ths=thạc sĩ|ts=tiến sĩ|gs=giáo sư|pgs=phó giáo sư|ks=kỹ sư|ds=dược sĩ
nckh=nghiên cứu khoa học|cntt=công nghệ thông tin|gd&đt=giáo dục và đào tạo|gdđt=giáo dục và đào tạo|byt=bộ y tế
bct=bộ công thương|cđv=cổ động viên|vđv=vận động viên|clb=câu lạc bộ|đtqg=đội tuyển quốc gia
# ---- cơ quan, nhà nước
hđnd=hội đồng nhân dân|csgt=cảnh sát giao thông|pccc=phòng cháy chữa cháy|atgt=an toàn giao thông
gtvt=giao thông vận tải|tand=toà án nhân dân|vks=viện kiểm sát|đbqh=đại biểu quốc hội|qh=quốc hội
cqđt=cơ quan điều tra|nđ=nghị định|qđ=quyết định|đcsvn=đảng cộng sản việt nam
# ---- địa danh
hp=Hải Phòng|vt=Vũng Tàu|đl=Đà Lạt|pq=Phú Quốc|tb=Tân Bình|tđ=Thủ Đức|tx=thị xã|tq=Trung Quốc|hq=Hàn Quốc|nb=Nhật Bản
tp.hcm=thành phố Hồ Chí Minh|tp hcm=thành phố Hồ Chí Minh|q1=quận một|q2=quận hai|q3=quận ba|q4=quận bốn
q5=quận năm|q6=quận sáu|q7=quận bảy|q8=quận tám|q9=quận chín|q10=quận mười|q11=quận mười một|q12=quận mười hai
# ---- dịp, ngày lễ, thời gian
sn=sinh nhật|snvv=sinh nhật vui vẻ|hpbd=háp pi bớt đây|24/7=hai mươi tư trên bảy|8/3=tám tháng ba
20/10=hai mươi tháng mười|20/11=hai mươi tháng mười một|30/4=ba mươi tháng tư|1/5=một tháng năm|2/9=hai tháng chín
14/2=mười bốn tháng hai|1/6=một tháng sáu|25/12=hai mươi lăm tháng mười hai|1/1=một tháng một
# ---- giới trẻ, mạng xã hội
crush=cờ rớt|fa=ép ây|bff=bi ép ép|bestie=bét ti|idol=ai đồn|fandom=phen đôm|hater=hết tơ|anti=an ti
vibe=vai b|flex=phờ lếch|chill=chiu|cringe=cờ rinh|trend=trên|viral=vai rồ|hot=hót|hotgirl=hót gơn|hotboy=hót boi
check-in=chéc in|checkin=chéc in|feedback=phít béc|review=ri viu|unbox=ăn bốc|unboxing=ăn bốc xinh|hashtag=hát tác
follow=phô lâu|share=se|like=lai|inbox=in bốc|admin=át min|livestream=lai xờ trim|stream=xờ trim
streamer=xờ tri mơ|freeship=phờ ri síp|ship=síp|shipper=síp pơ|voucher=vao chờ|combo=com bô|deal=đìu|sale=seo
online=on lai|offline=óp lai|noob=núp|boss=bót|team=tim|game=ghêm|gamer=ghêm mơ|skin=xờ kin|app=áp
wifi=quai phai|wi-fi=quai phai|link=lính
# ---- thương hiệu, nền tảng
facebook=phây búc|instagram=in-sta-gram|ytb=du túp|youtube=du túp|google=gu gồ|zalo=da lô|shopee=sốp pi
lazada=la da đa|tiki=ti ki|tiktok=tích tốc|netflix=nét phờ lích|spotify=xờ pốt ti phai|iphone=ai phôn|ipad=ai pát
macbook=mác búc|samsung=sam sung|oppo=ô pô|xiaomi=xi ao mi|vinfast=vin phát|vinhomes=vin hôm|vingroup=vin gờ rúp
momo=mô mô|viettel=việt ten|mobifone=mô bi phôn|vinaphone=vi na phôn|vietcombank=việt com banh
techcombank=téc com banh|grab=gráp|uber=u bơ|telegram=tê lê gram|tele=tê lê|twitter=tuýt tơ|twt=tuýt tơ
chatgpt=chát gi pi ti|messenger=mét sen giơ|mess=mét|threads=thờ rét|capcut=cắp cắt
# ---- công nghệ (viết thường)
sos=ét ô ét|gps=gi pi ét|vpn=vi pi en|usb=diu ét bi|led=lét|pc=pi xi|cpu=xi pi diu|gpu=gi pi diu|ssd=ét ét đi
hdd=ếch đi đi|dvd=đi vi đi|atm=ây ti em|qr=kiu a|sms=ét em ét|otp=ô ti pi|mc=em xi|dj=đi gây|mv=em vi|ost=ô ét ti
ios=ai ô ét|vr=vi a
"""

# những khoá dùng cả khi viết IN HOA (vì là từ viết tắt thật, không phải tiếng lóng)
UPPER_OK = set("""ok vn hn sg hcm tphcm ubnd thpt thcs cskh bhxh bhyt bhtn hđnd csgt pccc atgt gtvt tand vks cmnd cccd
tnhh btc bgk bgh bqt đh đhqg đhbk thptqg gvcn gvbm cntt mxh bđs cn tx tq hq nb hp ths ts gs pgs ceo cfo cto kpi okr cod
ot pr hr seo vip sos gps vpn usb led pc cpu gpu ssd hdd dvd atm qr sms otp mc dj mv ost ios vr""".split())
UPPER_OK |= {f"t{i}" for i in range(2, 8)} | {f"q{i}" for i in range(1, 13)}


def parse() -> dict[str, str]:
    out: dict[str, str] = {}
    for line in _RAW.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        for pair in line.split("|"):
            if "=" in pair:
                k, v = pair.split("=", 1)
                if k.strip() and v.strip():
                    out[k.strip().lower()] = v.strip()
    return out


EXTRA = parse()
