#pylint:disable=W0702
#pylint:disable=W0621
#pylint:disable=E1101
#pylint:disable=W0612
#pylint:disable=W0611
#pylint:disable=W0622
#pylint:disable=W0401
#pylint:disable=W0718
from pywebio import start_server
from pywebio.output import *
from pywebio.input import *
from pywebio.session import *
import requests
import yt_dlp
import tempfile
import os
import re
import mimetypes
from urllib.parse import urlparse
import base64
from io import BytesIO

APP_TITLE = "تحميل الملفات الشامل - من أي موقع أو تطبيق"
LOGO_URL = "https://cdn-icons-png.flaticon.com/512/2917/2917995.png"

# ===== قائمة سور القرآن =====
QURAN = {
    "الفاتحة": "https://server8.mp3quran.net/afs/001.mp3",
    "البقرة": "https://server8.mp3quran.net/afs/002.mp3",
    "آل عمران": "https://server8.mp3quran.net/afs/003.mp3",
    # ... (جميع السور الأخرى)
    "الناس": "https://server8.mp3quran.net/afs/114.mp3"
}

# ===== تنظيف اسم الملف =====
def safe_filename(name):
    return re.sub(r'[\\/*?:"<>|]', "", name)

# ===== تحويل روابط YouTube المختصرة =====
def normalize_youtube(url):
    if "youtu.be" in url:
        video_id = url.split("/")[-1].split("?")[0]
        return f"https://www.youtube.com/watch?v={video_id}"
    if "m.youtube.com" in url:
        return url.replace("m.youtube.com", "www.youtube.com")
    return url

# ===== استخراج معلومات الفيديو =====
def get_video_info(url):
    try:
        ydl_opts = {'quiet': True}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return {
                'title': info.get('title', 'فيديو'),
                'thumbnail': info.get('thumbnail', ''),
                'duration': info.get('duration', 0),
                'webpage_url': info.get('webpage_url', url),
                'extractor': info.get('extractor', 'unknown')
            }
    except Exception as e:
        return None

# ===== تنسيق المدة =====
def format_duration(seconds):
    if not seconds:
        return "غير معروف"
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    else:
        return f"{minutes}:{seconds:02d}"

# ===== تشغيل المحتوى قبل التحميل =====
def play_content(url, content_type):
    """تشغيل المحتوى مباشرة في المتصفح"""
    
    if content_type == 'video':
        put_html(f"""
            <div style='text-align:center; margin:20px 0; padding:15px; background:#f9f9f9; border-radius:10px;'>
                <h3>🎬 تشغيل الفيديو</h3>
                <div style='position:relative; padding-bottom:56.25%; height:0; overflow:hidden; margin:15px 0;'>
                    <iframe src='{url}' 
                            style='position:absolute; top:0; left:0; width:100%; height:100%; border-radius:8px;' 
                            frameborder='0' 
                            allowfullscreen>
                    </iframe>
                </div>
                <p style='color:#666;'>💡 يمكنك مشاهدة الفيديو أعلاه قبل التحميل</p>
            </div>
        """)
    
    elif content_type == 'music':
        put_html(f"""
            <div style='text-align:center; margin:20px 0; padding:15px; background:#f9f9f9; border-radius:10px;'>
                <h3>🎵 تشغيل الموسيقى</h3>
                <audio controls style='width:100%; margin:15px 0;'>
                    <source src='{url}' type='audio/mpeg'>
                    المتصفح لا يدعم تشغيل الصوت
                </audio>
                <p style='color:#666;'>💡 يمكنك الاستماع إلى المقطع الصوتي أعلاه قبل التحميل</p>
            </div>
        """)
    
    elif content_type == 'image':
        put_html(f"""
            <div style='text-align:center; margin:20px 0; padding:15px; background:#f9f9f9; border-radius:10px;'>
                <h3>🖼️ عرض الصورة</h3>
                <img src='{url}' 
                     style='max-width:100%; max-height:400px; border-radius:8px; box-shadow:0 4px 15px rgba(0,0,0,0.2); margin:15px 0;'>
                <p style='color:#666;'>💡 يمكنك معاينة الصورة أعلاه قبل التحميل</p>
            </div>
        """)
    
    elif content_type in ['file', 'app']:
        put_html(f"""
            <div style='text-align:center; margin:20px 0; padding:15px; background:#f9f9f9; border-radius:10px;'>
                <h3>📦 معلومات الملف</h3>
                <div style='font-size:48px; margin:15px 0;'>📄</div>
                <p><strong>الرابط:</strong> {url}</p>
                <p style='color:#666;'>💡 هذا النوع من الملفات لا يمكن تشغيله مباشرة في المتصفح</p>
            </div>
        """)

# ===== معاينة المحتوى قبل التحميل =====
def preview_content(url, content_type):
    """عرض معاينة للمحتوى قبل التحميل"""
    
    if content_type == 'video':
        video_info = get_video_info(url)
        if video_info:
            put_html(f"""
                <div style='text-align:center; margin:20px 0; padding:15px; background:#f9f9f9; border-radius:10px;'>
                    <h3>🎬 معاينة الفيديو</h3>
                    <img src='{video_info['thumbnail']}' width='300' style='border-radius:8px; margin:10px 0;'>
                    <p><strong>العنوان:</strong> {video_info['title']}</p>
                    <p><strong>المدة:</strong> {format_duration(video_info['duration'])}</p>
                    <p><strong>المصدر:</strong> {video_info['extractor']}</p>
                </div>
            """)
        else:
            put_warning("⚠️ لا يمكن معاينة هذا الفيديو")
    
    elif content_type == 'music':
        video_info = get_video_info(url)
        if video_info:
            put_html(f"""
                <div style='text-align:center; margin:20px 0; padding:15px; background:#f9f9f9; border-radius:10px;'>
                    <h3>🎵 معاينة الموسيقى</h3>
                    <img src='{video_info['thumbnail']}' width='200' style='border-radius:8px; margin:10px 0;'>
                    <p><strong>العنوان:</strong> {video_info['title']}</p>
                    <p><strong>المدة:</strong> {format_duration(video_info['duration'])}</p>
                    <p><strong>المصدر:</strong> {video_info['extractor']}</p>
                </div>
            """)
        else:
            put_warning("⚠️ لا يمكن معاينة هذا المحتوى الصوتي")
    
    elif content_type == 'image':
        put_html(f"""
            <div style='text-align:center; margin:20px 0; padding:15px; background:#f9f9f9; border-radius:10px;'>
                <h3>🖼️ معاينة الصورة</h3>
                <img src='{url}' style='max-width:100%; max-height:300px; border-radius:8px; box-shadow:0 2px 10px rgba(0,0,0,0.2);'>
                <p style='margin-top:10px;'><strong>الرابط:</strong> {url}</p>
            </div>
        """)
    
    elif content_type == 'file':
        try:
            head = requests.head(url, timeout=10, allow_redirects=True)
            content_type_header = head.headers.get('content-type', '')
            content_length = head.headers.get('content-length', 0)
            
            file_size = "غير معروف"
            if content_length:
                size_mb = int(content_length) // 1024 // 1024
                file_size = f"{size_mb} ميجابايت" if size_mb > 0 else f"{int(content_length)//1024} كيلوبايت"
            
            put_html(f"""
                <div style='text-align:center; margin:20px 0; padding:15px; background:#f9f9f9; border-radius:10px;'>
                    <h3>📂 معاينة الملف</h3>
                    <div style='font-size:48px; margin:15px 0;'>📄</div>
                    <p><strong>نوع الملف:</strong> {content_type_header.split(';')[0]}</p>
                    <p><strong>الحجم التقريبي:</strong> {file_size}</p>
                    <p><strong>الرابط:</strong> {url}</p>
                </div>
            """)
        except:
            put_warning("⚠️ لا يمكن معاينة معلومات الملف")
    
    elif content_type == 'app':
        put_html(f"""
            <div style='text-align:center; margin:20px 0; padding:15px; background:#f9f9f9; border-radius:10px;'>
                <h3>📱 معاينة التطبيق</h3>
                <div style='font-size:48px; margin:15px 0;'>📱</div>
                <p><strong>نوع الملف:</strong> تطبيق APK</p>
                <p><strong>الرابط:</strong> {url}</p>
                <p style='color:orange;'><strong>⚠️ تنبيه:</strong> تأكد من مصدر التطبيق قبل التحميل</p>
            </div>
        """)

# ===== تحميل المحتوى من أي موقع =====
def download_from_any_site():
    clear()
    put_button("⬅ العودة إلى الرئيسية", onclick=index, color='light')
    
    put_markdown("## 🌐 تحميل من أي موقع أو تطبيق")
    put_info("يمكنك استخدام هذه الأداة لتحميل المحتوى من أي موقع ويب أو تطبيق مثل: يوتيوب، فيسبوك، تيك توك، تويتر، انستغرام، وغيرها الكثير.")
    
    url = input("أدخل الرابط:", type=TEXT, required=True, 
                placeholder="https://example.com أو أي رابط من تطبيق")
    
    # محاولة تحديد نوع المحتوى
    parsed_url = urlparse(url)
    domain = parsed_url.netloc.lower()
    content_type = None
    
    if "youtu.be" in domain or "youtube.com" in domain:
        url = normalize_youtube(url)
        content_type = 'video'
        put_success("تم التعرف على رابط يوتيوب")
    elif "tiktok.com" in domain:
        content_type = 'video'
        put_success("تم التعرف على رابط تيك توك")
    elif "instagram.com" in domain:
        content_type = 'video'
        put_success("تم التعرف على رابط انستغرام")
    elif "facebook.com" in domain or "fb.com" in domain:
        content_type = 'video'
        put_success("تم التعرف على رابط فيسبوك")
    elif "twitter.com" in domain or "x.com" in domain:
        content_type = 'video'
        put_success("تم التعرف على رابط تويتر")
    elif "soundcloud.com" in domain:
        content_type = 'music'
        put_success("تم التعرف على رابط ساوندكلاود")
    elif url.endswith(('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg')):
        content_type = 'image'
        put_success("تم التعرف على رابط صورة")
    elif url.endswith(('.mp3', '.wav', '.ogg', '.m4a')):
        content_type = 'music'
        put_success("تم التعرف على رابط صوتي")
    elif url.endswith(('.mp4', '.avi', '.mov', '.wmv', '.flv')):
        content_type = 'video'
        put_success("تم التعرف على رابط فيديو")
    elif url.endswith(('.apk', '.ipa')):
        content_type = 'app'
        put_success("تم التعرف على رابط تطبيق")
    elif url.endswith(('.pdf', '.doc', '.docx', '.xls', '.xlsx', '.zip', '.rar')):
        content_type = 'file'
        put_success("تم التعرف على رابط ملف")
    else:
        put_warning("لم نتمكن من تحديد نوع المحتوى تلقائياً. يرجى اختيار النوع يدوياً:")
        content_type = select("اختر نوع المحتوى:", options=[
            ('فيديو', 'video'),
            ('موسيقى/صوت', 'music'),
            ('صورة', 'image'),
            ('ملف', 'file'),
            ('تطبيق', 'app')
        ])
    
    # عرض معاينة المحتوى
    if content_type:
        put_markdown("## 👀 معاينة المحتوى")
        preview_content(url, content_type)
        
        # تشغيل المحتوى إذا كان قابلاً للتشغيل
        if content_type in ['video', 'music', 'image']:
            put_markdown("## ▶️ تشغيل المحتوى")
            play_content(url, content_type)
        
        # سؤال المستخدم إذا كان يريد التحميل
        choice = actions("هل تريد تحميل هذا المحتوى؟", ['نعم، قم بالتحميل', 'لا، العودة'])
        
        if choice == 'نعم، قم بالتحميل':
            if content_type == 'video':
                download_video(url)
            elif content_type == 'music':
                download_music(url)
            elif content_type == 'image':
                download_image(url)
            elif content_type == 'file':
                download_file(url)
            elif content_type == 'app':
                download_app(url)

# ===== تحميل الفيديو =====
def download_video(url=None):
    if not url:
        clear()
        put_button("⬅ العودة إلى الرئيسية", onclick=index, color='light')
        url = input("أدخل رابط الفيديو:", type=TEXT, required=True)
    
    url = normalize_youtube(url)
    
    with put_loading(shape='grow', color='primary'):
        video_info = get_video_info(url)
    
    if not video_info:
        put_error("عذراً، لا يمكن تحميل هذا الفيديو.")
        return
    
    # معاينة وتشغيل الفيديو
    put_markdown("## 👀 معاينة الفيديو")
    preview_content(url, 'video')
    put_markdown("## ▶️ تشغيل الفيديو")
    play_content(url, 'video')
    
    quality = select("اختر جودة التحميل:", options=[
        ('أعلى جودة', 'best'),
        ('1080p', '137'),
        ('720p', '136'),
        ('480p', '135'),
        ('360p', '134')
    ], value='best')
    
    if actions("هل تريد تحميل الفيديو؟", ["نعم", "لا"]) == "نعم":
        try:
            with put_loading(shape='border', color='primary'):
                with tempfile.TemporaryDirectory() as tmpdir:
                    opts = {"format": quality, "outtmpl": f"{tmpdir}/%(title)s.%(ext)s"}
                    with yt_dlp.YoutubeDL(opts) as ydl:
                        info = ydl.extract_info(url, download=True)
                        fname = ydl.prepare_filename(info)
                    
                    file_size = os.path.getsize(fname)
                    put_success("✅ تم تحميل الفيديو بنجاح!")
                    put_html(f"<p>📦 حجم الملف: {file_size//1024//1024} ميجابايت</p>")
                    put_file(os.path.basename(fname), open(fname, "rb").read())
            
            toast("تم تحميل الفيديو ✅", duration=3)
        except Exception as e:
            put_error(f"❌ خطأ: {str(e)}")

# ===== تحميل الموسيقى =====
def download_music(url=None):
    if not url:
        clear()
        put_button("⬅ العودة إلى الرئيسية", onclick=index, color='light')
        url = input("أدخل رابط الموسيقى:", type=TEXT, required=True)
    
    url = normalize_youtube(url)
    
    with put_loading(shape='grow', color='primary'):
        video_info = get_video_info(url)
    
    if not video_info:
        put_error("عذراً، لا يمكن تحميل هذا المحتوى الصوتي.")
        return
    
    # معاينة وتشغيل الموسيقى
    put_markdown("## 👀 معاينة الموسيقى")
    preview_content(url, 'music')
    put_markdown("## ▶️ تشغيل الموسيقى")
    play_content(url, 'music')
    
    if actions("هل تريد تحميل الموسيقى؟", ["نعم", "لا"]) == "نعم":
        try:
            with put_loading(shape='border', color='primary'):
                with tempfile.TemporaryDirectory() as tmpdir:
                    opts = {
                        "format": "bestaudio/best",
                        "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}],
                        "outtmpl": f"{tmpdir}/%(title)s.%(ext)s"
                    }
                    with yt_dlp.YoutubeDL(opts) as ydl:
                        info = ydl.extract_info(url, download=True)
                        fname = os.path.splitext(ydl.prepare_filename(info))[0] + ".mp3"
                    
                    file_size = os.path.getsize(fname)
                    put_success("✅ تم تحميل الموسيقى بنجاح!")
                    put_html(f"<p>📦 حجم الملف: {file_size//1024//1024} ميجابايت</p>")
                    put_file(os.path.basename(fname), open(fname, "rb").read())
            
            toast("تم تحميل الموسيقى ✅", duration=3)
        except Exception as e:
            put_error(f"❌ خطأ: {str(e)}")

# ===== تحميل الصور =====
def download_image(url=None):
    if not url:
        clear()
        put_button("⬅ العودة إلى الرئيسية", onclick=index, color='light')
        url = input("أدخل رابط الصورة:", type=TEXT, required=True)
    
    # معاينة وتشغيل الصورة
    put_markdown("## 👀 معاينة الصورة")
    preview_content(url, 'image')
    put_markdown("## ▶️ عرض الصورة")
    play_content(url, 'image')
    
    if actions("هل تريد تحميل هذه الصورة؟", ["نعم", "لا"]) == "نعم":
        try:
            with put_loading(shape='border', color='primary'):
                resp = requests.get(url, timeout=30, stream=True)
                resp.raise_for_status()
                
                content_type = resp.headers.get('content-type', '')
                ext = mimetypes.guess_extension(content_type.split(';')[0]) or '.bin'
                
                fname = safe_filename(url.split("/")[-1].split("?")[0] or "image")
                if not os.path.splitext(fname)[1]:
                    fname += ext
                
                content = resp.content
                put_success("✅ تم تحميل الصورة بنجاح!")
                put_html(f"<p>📦 حجم الملف: {len(content)//1024} كيلوبايت</p>")
                put_file(fname, content)
            
            toast(f"تم تحميل {fname} ✅", duration=3)
        except Exception as e:
            put_error(f"❌ خطأ: {str(e)}")

# ===== تحميل ملف =====
def download_file(url=None):
    if not url:
        clear()
        put_button("⬅ العودة إلى الرئيسية", onclick=index, color='light')
        url = input("أدخل رابط الملف:", type=TEXT, required=True)

    put_markdown("## 👀 معاينة الملف")
    preview_content(url, 'file')

    if actions("هل تريد تحميل هذا الملف؟", ["نعم", "لا"]) == "نعم":
        try:
            with put_loading(shape='border', color='primary'):
                resp = requests.get(url, timeout=30, stream=True)
                resp.raise_for_status()
                
                content = resp.content
                
                fname = safe_filename(url.split('/')[-1].split('?')[0] or 'file')
                if not '.' in fname:
                    content_type = resp.headers.get('content-type', '').split(';')[0]
                    ext = mimetypes.guess_extension(content_type)
                    if ext:
                        fname += ext
                
                put_success("✅ تم تحميل الملف بنجاح!")
                put_html(f"<p>📦 حجم الملف: {len(content)//1024} كيلوبايت</p>")
                put_file(fname, content)
            
            toast(f"تم تحميل {fname} ✅", duration=3)
        except Exception as e:
            put_error(f"❌ خطأ في تحميل الملف: {str(e)}")
            
# ===== تحميل تطبيق =====
def download_app(url=None):
    if not url:
        clear()
        put_button("⬅ العودة إلى الرئيسية", onclick=index, color='light')
        url = input("أدخل رابط التطبيق:", type=TEXT, required=True)

    put_markdown("## 👀 معاينة التطبيق")
    preview_content(url, 'app')

    if actions("هل تريد تحميل هذا التطبيق؟", ["نعم", "لا"]) == "نعم":
        try:
            with put_loading(shape='border', color='primary'):
                resp = requests.get(url, timeout=30, stream=True)
                resp.raise_for_status()
                
                content = resp.content
                
                fname = safe_filename(url.split('/')[-1].split('?')[0] or 'app')
                if not fname.endswith('.apk'):
                    fname += '.apk'
                
                put_success("✅ تم تحميل التطبيق بنجاح!")
                put_html(f"<p>📦 حجم الملف: {len(content)//1024//1024} ميجابايت</p>")
                put_file(fname, content)
            
            toast(f"تم تحميل {fname} ✅", duration=3)
        except Exception as e:
            put_error(f"❌ خطأ في تحميل التطبيق: {str(e)}")

# ===== قائمة سور القرآن وتحميلها =====
def quran_menu():
    clear()
    put_button("⬅ العودة إلى الرئيسية", onclick=index, color='light')
    put_markdown("## 📖 تحميل سور القرآن الكريم")
    put_info("اختر السورة التي ترغب في الاستماع إليها أو تحميلها.")
    
    # إنشاء أزرار لكل سورة
    for sura_name, sura_url in QURAN.items():
        put_button(sura_name, onclick=lambda name=sura_name, url=sura_url: download_quran_sura(name, url), color='primary', outline=True)
        
def download_quran_sura(sura_name, sura_url):
    clear()
    put_button("⬅ العودة إلى قائمة السور", onclick=quran_menu, color='light')
    put_markdown(f"## {sura_name}")
    
    put_info("يتم الآن تشغيل السورة تلقائياً. يمكنك الاستماع إليها قبل التحميل.")
    
    play_content(sura_url, 'music')
    
    if actions("هل تريد تحميل هذه السورة؟", ["نعم، قم بالتحميل", "لا، العودة"]) == "نعم، قم بالتحميل":
        try:
            with put_loading(shape='border', color='primary'):
                resp = requests.get(sura_url, timeout=30, stream=True)
                resp.raise_for_status()
                
                content = resp.content
                fname = f"{sura_name}.mp3"
                
                put_success(f"✅ تم تحميل سورة {sura_name} بنجاح!")
                put_file(fname, content)
            
            toast(f"تم تحميل سورة {sura_name} ✅", duration=3)
        except Exception as e:
            put_error(f"❌ خطأ في تحميل السورة: {str(e)}")
    else:
        quran_menu()

# ===== الصفحة الرئيسية =====
def index():
    clear()
    put_html(f"""
        <div style='max-width:800px; margin:0 auto; padding:20px;'>
            <h1 style='text-align:center; color:#1E90FF; font-family:Arial, sans-serif;'>{APP_TITLE}</h1>
            <div style='text-align:center; margin-bottom:20px;'>
                <img src='{LOGO_URL}' width='140' style='border-radius:15px; box-shadow: 0 4px 10px rgba(0,0,0,0.2);'>
            </div>
            <p style='text-align:center; color:#666;'>أداة متكاملة لتحميل وتشغيل المحتوى من أي موقع أو تطبيق</p>
            <hr style='border:1px solid #ddd; margin-bottom:30px;'>
        </div>
    """)
    
    put_button("🌐 تحميل من أي موقع", onclick=lambda: navigate("any_site"), color='danger', outline=True)
    put_button("📹 تحميل فيديو", onclick=lambda: navigate("video"), color='info', outline=True)
    put_button("🎵 تحميل موسيقى", onclick=lambda: navigate("music"), color='success', outline=True)
    put_button("🖼️ تحميل صورة", onclick=lambda: navigate("image"), color='warning', outline=True)
    put_button("📂 تحميل ملف", onclick=lambda: navigate("file"), color='primary', outline=True)
    put_button("📱 تحميل تطبيق", onclick=lambda: navigate("app"), color='secondary', outline=True)
    put_button("📖 تحميل سور القرآن", onclick=lambda: navigate("quran"), color='dark', outline=True)
    
    put_html("""
        <div style='text-align:center; margin-top:40px; padding:15px; background:#f9f9f9; border-radius:10px;'>
            <h3>🎯 الميزات الجديدة</h3>
            <p>✅ تشغيل الفيديو مباشرة في الإصدار</p>
            <p>✅ تشغيل الصوت عبر مشغل المدمج</p>
            <p>✅ عرض الصور بحجم كامل</p>
            <p>✅ تأكيد قبل التنزيلات بعد المعاينة</p>
            <br>
            <h3>🌍 المدعومة</h3>
            <p>يوتيوب، فيسبوك، انستغرام، تيك توك، تويتر، ساوندكلاود</p>
        </div>
    """)

# ===== التنقل بين الصفحات =====
def navigate(choice):
    if choice == "any_site":
        download_from_any_site()
    elif choice == "video":
        download_video()
    elif choice == "music":
        download_music()
    elif choice == "image":
        download_image()
    elif choice == "file":
        download_file()
    elif choice == "app":
        download_app()
    elif choice == "quran":
        quran_menu()

# ===== تشغيل السيرفر =====
if __name__ == "__main__":
    start_server(index, port=8080, debug=True, cdn=False)