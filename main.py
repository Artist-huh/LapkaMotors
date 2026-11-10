import webbrowser
from urllib.parse import quote
import customtkinter as ctk
from tkinter import messagebox
from datetime import date, datetime
from app.database.cloud_db import CloudDatabase
from auth import get_current_user
from auth_window import AuthWindow
from pathlib import Path
from PIL import Image, ImageOps, ImageEnhance


ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

BG="#171717"; SIDE="#202020"; CARD="#252525"; CARD2="#303030"
BEIGE="#E7C69F"; BEIGE_HOVER="#D6B58F"; TEXT="#F4EEE7"; MUTED="#B8ADA2"
GREEN="#82B878"; RED="#D77968"

BRANDS = {
    "Opel": ["Astra", "Corsa", "Insignia", "Vectra", "Zafira"],
    "LADA": ["Granta", "Vesta", "Niva", "Kalina", "Priora"],
    "Toyota": ["Camry", "Corolla", "RAV4", "Land Cruiser", "Yaris"],
    "BMW": ["3 Series", "5 Series", "X3", "X5", "1 Series"],
    "Mercedes-Benz": ["C-Class", "E-Class", "S-Class", "GLC", "GLE"],
    "Audi": ["A3", "A4", "A6", "Q5", "Q7"],
    "Volkswagen": ["Polo", "Golf", "Passat", "Tiguan", "Touareg"],
    "Kia": ["Rio", "Ceed", "Sportage", "Sorento", "K5"],
    "Hyundai": ["Solaris", "Elantra", "Tucson", "Santa Fe", "Creta"],
    "Nissan": ["Almera", "Qashqai", "X-Trail", "Juke", "Teana"],
    "Honda": ["Civic", "Accord", "CR-V", "Pilot", "Jazz"],
    "Ford": ["Focus", "Mondeo", "Kuga", "Fiesta", "Explorer"],
    "Renault": ["Logan", "Sandero", "Duster", "Arkana", "Kaptur"],
    "Chevrolet": ["Cruze", "Lacetti", "Aveo", "Captiva", "Tahoe"],
    "Skoda": ["Octavia", "Rapid", "Superb", "Kodiaq", "Fabia"]
}

SERVICES=["Замена масла","Техническое обслуживание (ТО)","Заправка",
          "Замена шин","Замена фильтров","Другое"]

class LapkaApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Lapka Motors")
        self.geometry("1220x790"); self.minsize(1000,680)
        self.logo_icon = ctk.CTkImage(
            light_image=Image.open("assets/lapka_logo.png"),
            dark_image=Image.open("assets/lapka_logo.png"),
            size=(32, 32)
)
        self.configure(fg_color=BG)
        self.db=CloudDatabase(); self.selected_id=None
        self.grid_columnconfigure(1,weight=1); self.grid_rowconfigure(0,weight=1)
        self.sidebar = ctk.CTkFrame(
            self, width=225, corner_radius=0, fg_color="#000000"
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        # Фирменный логотип Lapka Motors
        logo_path = Path(__file__).resolve().parents[1] / "assets" / "images" / "lapka_logo.png"

        if logo_path.exists():
            with Image.open(logo_path) as source_image:
                logo_file = source_image.convert("RGB")
                width, height = logo_file.size
                # Обрезаем свободные чёрные поля вокруг самого логотипа.
                logo_file = logo_file.crop((
                    int(width * 0.05), int(height * 0.25),
                    int(width * 0.95), int(height * 0.65)
                ))

            self.logo_image = ctk.CTkImage(
                light_image=logo_file,
                dark_image=logo_file,
                size=(195, 43)
            )
            ctk.CTkLabel(
                self.sidebar,
                text="",
                image=self.logo_image,
                fg_color="transparent"
            ).pack(padx=10, pady=(25, 5))
        else:
            print("Логотип не найден:", logo_path)
            ctk.CTkLabel(
                self.sidebar,
                text="LAPKA MOTORS",
                text_color=BEIGE,
                font=ctk.CTkFont("Segoe UI", 22, "bold")
            ).pack(anchor="w", padx=25, pady=(32, 5))

        # Подпись под логотипом
        ctk.CTkLabel(
            self.sidebar,
            text="ВАШ АВТОМОБИЛЬНЫЙ ПОМОЩНИК",
            text_color=MUTED,
            font=ctk.CTkFont("Segoe UI", 8, "bold")
        ).pack(anchor="w", padx=26, pady=(0, 35))

        # Навигация
        self.nav = {}
        for name, ico in [
            ("Главная", "⌂"),
            ("Мой гараж", "▣"),
            ("Обслуживание", "⚒"),
            ("Болячки", "⚠"),
            ("Напоминания", "◷"),
            ("Автосервис", "🔧"),
            ("Настройки", "⚙")
        ]:
            b = ctk.CTkButton(
                self.sidebar,
                text=f"{ico}    {name}",
                anchor="w",
                height=45,
                corner_radius=10,
                fg_color="transparent",
                hover_color=CARD2,
                text_color=TEXT,
                font=ctk.CTkFont("Segoe UI", 13),
                command=lambda n=name: self.show(n)
            )
            b.pack(fill="x", padx=14, pady=4)
            self.nav[name] = b

        # Нижняя подпись
        ctk.CTkLabel(
            self.sidebar,
            text="LAPKA MOTORS  for  DESKTOP",
            text_color="#776E65",
            font=ctk.CTkFont("Segoe UI", 9)
        ).pack(side="bottom", anchor="w", padx=22, pady=22)

        self.area = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        self.area.grid(row=0, column=1, sticky="nsew", padx=28, pady=22)

        cars = self.db.cars()
        if cars:
            self.selected_id = cars[0]["id"]
        self.show("Главная")

    def clear(self):
        for w in self.area.winfo_children():w.destroy()

    def show(self,page):
        for n,b in self.nav.items():
            active=n==page
            b.configure(fg_color=BEIGE if active else "transparent",
                        text_color="#211A14" if active else TEXT)
        self.clear()
        {
            "Главная": self.home,
            "Мой гараж": self.garage,
            "Болячки": self.ailments,
            "Обслуживание": self.service,
            "Напоминания": self.reminders,
            "Автосервис": self.auto_service,
            "Настройки": self.settings
        }.get(page, self.home)()

    def heading(self,title,sub):
        ctk.CTkLabel(self.area,text=title,text_color=TEXT,
            font=ctk.CTkFont("Segoe UI",28,"bold")).pack(anchor="w",pady=(8,3))
        ctk.CTkLabel(self.area,text=sub,text_color=MUTED,
            font=ctk.CTkFont("Segoe UI",12)).pack(anchor="w",pady=(0,20))

    def card(self, parent=None, width=None):
        options = {
            "fg_color": CARD,
            "corner_radius": 17
        }

        if width is not None:
            options["width"] = width

        frame = ctk.CTkFrame(
            parent if parent is not None else self.area,
            **options
        )

        return frame

    def primary(self,parent,text,command,width=190):
        return ctk.CTkButton(parent,text=text,command=command,width=width,height=42,
            corner_radius=11,fg_color=BEIGE,hover_color=BEIGE_HOVER,text_color="#211A14",
            font=ctk.CTkFont("Segoe UI",12,"bold"))

    def secondary(self, parent, text, command, width=130):
        return ctk.CTkButton(
            parent,
            text=text,
            command=command,
            width=width,
            height=38,
            corner_radius=10,
            fg_color="#111111",
            hover_color="#30251B",
            text_color="#E7C69F",
            border_width=1,
            border_color="#5A4632",
            font=ctk.CTkFont("Segoe UI", 12)
    )

    def empty(self,title,sub,command,button="＋ Добавить автомобиль"):
        p=self.card();p.pack(fill="x",pady=22)
        ctk.CTkLabel(p,text=title,text_color=TEXT,font=ctk.CTkFont(size=19,weight="bold")).pack(pady=(28,8))
        ctk.CTkLabel(p,text=sub,text_color=MUTED,wraplength=600).pack(pady=4)
        self.primary(p,button,command).pack(pady=(18,28))

    def car_image_path(self, car):
        """Возвращает путь к фотографии автомобиля с учётом имён файлов."""
        images_dir = Path(__file__).resolve().parents[1] / "assets" / "images"
        brand = car["brand"].lower()
        model = car["model"].lower().replace(" ", "_")

        # Основное имя файла по принятому в проекте правилу.
        candidates = [images_dir / f"{brand}_{model}.png"]

        # Совместимость с текущими именами файлов из папки пользователя.
        if brand == "opel" and model == "insignia":
            candidates.append(images_dir / "opel_instiga.png")
        if brand == "opel" and model == "zafira":
            candidates.append(images_dir / "opel_zafira (1).png")

        for candidate in candidates:
            if candidate.exists():
                return candidate
        return candidates[0]

    def home(self):
        self.heading("Главная","Ваш автомобиль и ближайшие напоминания")
        cars=self.db.cars()
        if not cars:
            self.empty("Добро пожаловать в Lapka Motors",
                "Добавьте первый автомобиль — здесь появятся пробег, обслуживание и напоминания.",self.add_car)
            return
        car=next((c for c in cars if c["id"]==self.selected_id),cars[0]);self.selected_id=car["id"]
        hero=ctk.CTkFrame(self.area, fg_color="#000000", corner_radius=19);hero.pack(fill="x",pady=(0,16))
        top=ctk.CTkFrame(hero,fg_color="transparent");top.pack(fill="x",padx=22,pady=(20,8))
        ctk.CTkLabel(top,text=f"{car['brand']} {car['model']}",text_color=TEXT,
            font=ctk.CTkFont("Segoe UI",25,"bold")).pack(side="left")
        menu=ctk.CTkOptionMenu(
            top,
            values=[f"{c['id']} | {c['brand']} {c['model']}" for c in cars],
            command=self.select_car,

            # Основной вид списка
             fg_color="#000000",
            button_color="#30251B",
            button_hover_color="#51402E",
            text_color="#E7C69F",

             # Выпадающее меню
            dropdown_fg_color="#000000",
            dropdown_hover_color="#30251B",
            dropdown_text_color="#E7C69F",

            corner_radius=12,
            width=245,
            height=38,
            font=ctk.CTkFont("Segoe UI", 12)
        )

        menu.set(f"{car['id']} | {car['brand']} {car['model']}")
        menu.pack(side="right")
        # Основная часть карточки: показатели слева, фотография справа.
        content = ctk.CTkFrame(hero, fg_color="transparent")
        content.pack(fill="x", padx=17, pady=(4, 19))

        stats = ctk.CTkFrame(content, fg_color="transparent")
        stats.pack(side="left", fill="both", expand=True, padx=(0, 12))

        ctk.CTkLabel(
            stats,
            text="ВАШ АВТОМОБИЛЬ",
            text_color=BEIGE,
            font=ctk.CTkFont(size=10, weight="bold")
        ).pack(anchor="w", padx=6, pady=(0, 12))

        due = self.db.due(car["id"], car["mileage"])
        overdue = sum(1 for x in due if x["overdue"])

        metrics = ctk.CTkFrame(stats, fg_color="transparent")
        metrics.pack(fill="both", expand=True)

        for label, value, color in [
            ("ТЕКУЩИЙ ПРОБЕГ", f"{car['mileage']:,} км".replace(",", " "), TEXT),
            ("ГОД ВЫПУСКА", str(car["year"] or "Не указан"), TEXT),
            ("ТРЕБУЮТ ВНИМАНИЯ", str(overdue), RED if overdue else GREEN)
        ]:
            tile = self.card(metrics)
            tile.pack(side="left", fill="both", expand=True, padx=5)
            ctk.CTkLabel(
                tile, text=label, text_color=MUTED,
                font=ctk.CTkFont(size=9, weight="bold")
            ).pack(anchor="w", padx=12, pady=(18, 7))
            ctk.CTkLabel(
                tile, text=value, text_color=color,
                font=ctk.CTkFont(size=17, weight="bold")
            ).pack(anchor="w", padx=12, pady=(0, 18))

        # Фотография пока добавлена для Opel Astra.
        photo_box = ctk.CTkFrame(
            content, width=390, height=219,
            fg_color="#000000", corner_radius=12
        )
        photo_box.pack(side="right", padx=(8, 0))
        photo_box.pack_propagate(False)

        photo_path = self.car_image_path(car)

        if photo_path.exists():
            with Image.open(photo_path) as source_image:
                car_photo = source_image.convert("RGB")

            self.car_photo_image = ctk.CTkImage(
                light_image=car_photo,
                dark_image=car_photo,
                size=(380, 214)
            )
            ctk.CTkLabel(
                photo_box,
                text="",
                image=self.car_photo_image,
                fg_color="transparent"
            ).pack(expand=True)
        else:
            ctk.CTkLabel(
                photo_box,
                text="ФОТОГРАФИЯ АВТОМОБИЛЯ\\nСКОРО ПОЯВИТСЯ",
                text_color="#8F877F",
                font=ctk.CTkFont("Segoe UI", 10, "bold"),
                justify="center"
            ).pack(expand=True)
        lower=ctk.CTkFrame(self.area,fg_color="transparent");lower.pack(fill="both",expand=True)
        left=self.card(lower);left.pack(side="left",fill="both",expand=True,padx=(0,9))
        right=self.card(lower,width=245);right.pack(side="left",fill="y",padx=(9,0))
        ctk.CTkLabel(left,text="Ближайшие напоминания",text_color=TEXT,
            font=ctk.CTkFont(size=17,weight="bold")).pack(anchor="w",padx=18,pady=(17,10))
        if due:
            for item in due[:5]:self.reminder_row(left,item)
        else:
            empty_state = ctk.CTkFrame(
                left,
                fg_color="transparent"
            )
            empty_state.pack(expand=True, fill="both", pady=20)

            ctk.CTkLabel(
                empty_state,
                text="◷",
                text_color=BEIGE,
                font=ctk.CTkFont(size=48)
            ).pack(pady=(25, 8))

            ctk.CTkLabel(
                empty_state,
                text="Пока всё спокойно",
                text_color=TEXT,
                font=ctk.CTkFont(size=19, weight="bold")
            ).pack(pady=5)

            ctk.CTkLabel(
                empty_state,
                text="Добавьте обслуживание, и Lapka Motors напомнит,\nкогда придёт время повторить процедуру.",
                text_color=MUTED,
                font=ctk.CTkFont(size=12),
                justify="center"
            ).pack(pady=5)

            self.primary(
                empty_state,
                "＋ Добавить обслуживание",
                self.add_record,
                220
            ).pack(pady=15)
        ctk.CTkLabel(right,text="Быстрые действия",text_color=TEXT,
            font=ctk.CTkFont(size=16,weight="bold")).pack(anchor="w",padx=16,pady=(18,14))
        self.primary(right,"＋ Добавить запись",self.add_record,210).pack(padx=13,pady=5)
        self.secondary(right,"Мой гараж",lambda:self.show("Мой гараж"),210).pack(padx=13,pady=5)
        self.secondary(right,"История обслуживания",lambda:self.show("Обслуживание"),210).pack(padx=13,pady=5)

    def reminder_row(self,parent,item):
        row=ctk.CTkFrame(parent,fg_color=CARD2,corner_radius=11);row.pack(fill="x",padx=13,pady=5)
        ctk.CTkLabel(row,text="●",text_color=RED if item["overdue"] else BEIGE).pack(side="left",padx=12)
        box=ctk.CTkFrame(row,fg_color="transparent");box.pack(side="left",fill="x",expand=True,pady=8)
        ctk.CTkLabel(box,text=item["service"],text_color=TEXT,font=ctk.CTkFont(size=12,weight="bold")).pack(anchor="w")
        ctk.CTkLabel(box,text=item["status"],text_color=MUTED,font=ctk.CTkFont(size=10)).pack(anchor="w")

    def select_car(self, label):
        # В подписи есть ID, поэтому одинаковые модели не путаются.
        try:
            self.selected_id = int(label.split("|", 1)[0].strip())
        except (ValueError, IndexError):
            return
        self.home()

    

    def garage(self):
        self.heading("Мой гараж", "Ваша коллекция автомобилей")

        cars = self.db.cars()

        # Верхняя панель
        top = ctk.CTkFrame(self.area, fg_color="transparent")
        top.pack(fill="x", pady=(0, 18))

        ctk.CTkLabel(
            top,
            text=f"АВТОМОБИЛИ  /  {len(cars)}",
            text_color=MUTED,
            font=ctk.CTkFont(size=11, weight="bold")
        ).pack(side="left")

        self.primary(
            top,
            "＋ Добавить автомобиль",
            self.add_car,
            210
        ).pack(side="right")

        if not cars:
            self.empty(
                "Гараж пока пуст",
                "Добавьте первый автомобиль в Lapka Motors.",
                self.add_car
            )
            return

        # Контейнер карточек
        container = ctk.CTkFrame(self.area, fg_color="transparent")
        container.pack(fill="both", expand=True)

        self.garage_images = []

        for car in cars:
            is_selected = car["id"] == self.selected_id

            card = ctk.CTkFrame(
                container,
                fg_color="#111111" if is_selected else CARD,
                corner_radius=17,
                border_width=1,
                border_color=BEIGE if is_selected else "#35302B"
            )
            card.pack(fill="x", pady=7)

            content = ctk.CTkFrame(card, fg_color="transparent")
            content.pack(fill="x", padx=16, pady=14)

            # Фотография: сохраняем пропорции, не растягиваем автомобиль.
            photo_box = ctk.CTkFrame(
                content,
                width=300,
                height=170,
                fg_color="#080808",
                corner_radius=12
            )
            photo_box.pack(side="left", padx=(0, 20))
            photo_box.pack_propagate(False)

            photo_path = self.car_image_path(car)

            if photo_path.exists():
                with Image.open(photo_path) as source:
                    # Заполняем всю область фотографии: убираем пустые поля
                    # сверху и снизу, не растягивая пропорции автомобиля.
                    photo = ImageOps.fit(
                        source.convert("RGB"),
                        (580, 320),
                        method=Image.Resampling.LANCZOS,
                        centering=(0.5, 0.52)
                    )
                    # Лёгкая резкость компенсирует уменьшение для интерфейса.
                    photo = ImageEnhance.Sharpness(photo).enhance(1.18)
                    photo = ImageEnhance.Contrast(photo).enhance(1.04)
                    canvas = photo.resize((290, 160), Image.Resampling.LANCZOS)

                image = ctk.CTkImage(
                    light_image=canvas,
                    dark_image=canvas,
                    size=(290, 160)
                )
                self.garage_images.append(image)

                ctk.CTkLabel(
                    photo_box,
                    text="",
                    image=image,
                    fg_color="transparent"
                ).pack(expand=True)
            else:
                ctk.CTkLabel(
                    photo_box,
                    text="LAPKA MOTORS",
                    text_color="#655D54",
                    font=ctk.CTkFont(size=13, weight="bold")
                ).pack(expand=True)

            # Информация об автомобиле
            info = ctk.CTkFrame(content, fg_color="transparent")
            info.pack(side="left", fill="both", expand=True, padx=(0, 12))

            if is_selected:
                ctk.CTkLabel(
                    info,
                    text="● ВЫБРАННЫЙ АВТОМОБИЛЬ",
                    text_color=BEIGE,
                    font=ctk.CTkFont(size=9, weight="bold")
                ).pack(anchor="w", pady=(2, 7))

            ctk.CTkLabel(
                info,
                text=f"{car['brand']} {car['model']}",
                text_color=TEXT,
                font=ctk.CTkFont(size=22, weight="bold")
            ).pack(anchor="w", pady=(0, 16))

            metrics = ctk.CTkFrame(info, fg_color="transparent")
            metrics.pack(anchor="w")

            for title, value in [
                ("ПРОБЕГ", f"{car['mileage']:,} км".replace(",", " ")),
                ("ГОД", str(car["year"] or "—"))
            ]:
                block = ctk.CTkFrame(
                    metrics,
                    fg_color="#242424",
                    corner_radius=9
                )
                block.pack(side="left", padx=(0, 9))

                ctk.CTkLabel(
                    block,
                    text=title,
                    text_color=MUTED,
                    font=ctk.CTkFont(size=9, weight="bold")
                ).pack(anchor="w", padx=12, pady=(9, 2))

                ctk.CTkLabel(
                    block,
                    text=value,
                    text_color=TEXT,
                    font=ctk.CTkFont(size=13, weight="bold")
                ).pack(anchor="w", padx=12, pady=(0, 9))

            # Компактная сетка действий вместо длинной вертикальной колонки.
            actions = ctk.CTkFrame(content, fg_color="transparent")
            actions.pack(side="right", padx=(8, 0))
            actions.grid_columnconfigure((0, 1), weight=1)

            self.primary(
                actions,
                "Выбрано" if is_selected else "Выбрать",
                lambda cid=car["id"]: self.choose_car(cid),
                112
            ).grid(row=0, column=0, padx=4, pady=4, sticky="ew")

            self.secondary(
                actions,
                "Профиль",
                lambda cid=car["id"]: self.car_profile(cid),
                112
            ).grid(row=0, column=1, padx=4, pady=4, sticky="ew")

            self.secondary(
                actions,
                "Пробег",
                lambda cid=car["id"]: self.change_mileage(cid),
                112
            ).grid(row=1, column=0, padx=4, pady=4, sticky="ew")

            self.secondary(
                actions,
                "Изменить",
                lambda cid=car["id"]: self.edit_car(cid),
                112
            ).grid(row=1, column=1, padx=4, pady=4, sticky="ew")

            self.secondary(
                actions,
                "Удалить",
                lambda cid=car["id"]: self.remove_car(cid),
                112
            ).grid(row=2, column=0, columnspan=2, padx=4, pady=4, sticky="ew")


    def choose_car(self,cid):
        self.selected_id=cid;self.show("Главная")

    def add_car(self):
        win=ctk.CTkToplevel(self);win.title("Добавить автомобиль");win.geometry("410x490")
        win.resizable(False,False);win.configure(fg_color=BG);win.transient(self);win.grab_set()
        ctk.CTkLabel(win,text="Добавить автомобиль",text_color=BEIGE,
            font=ctk.CTkFont(size=22,weight="bold")).pack(pady=(24,18))
        brand=ctk.StringVar(value="Opel");model=ctk.StringVar(value=BRANDS["Opel"][0])
        year=ctk.StringVar();mileage=ctk.StringVar(value="0")
        def label(s):ctk.CTkLabel(win,text=s,text_color=MUTED).pack(anchor="w",padx=32)
        label("Марка")
        def change_brand(value):
            model_menu.configure(values=BRANDS[value])
            model.set(BRANDS[value][0])
        ctk.CTkOptionMenu(win,values=list(BRANDS),variable=brand,
            command=change_brand).pack(fill="x",padx=32,pady=(4,12))
        label("Модель")
        model_menu=ctk.CTkOptionMenu(win,values=BRANDS["Opel"],variable=model);model_menu.pack(fill="x",padx=32,pady=(4,12))
        label("Год выпуска (необязательно)")
        ctk.CTkEntry(win,textvariable=year,placeholder_text="Например, 2019").pack(fill="x",padx=32,pady=(4,12))
        label("Текущий пробег, км")
        ctk.CTkEntry(win,textvariable=mileage).pack(fill="x",padx=32,pady=(4,18))
        def save():
            try:
                km=int(mileage.get());y=int(year.get()) if year.get().strip() else None
                if km<0 or (y is not None and not 1950<=y<=date.today().year+1):raise ValueError
            except ValueError:
                messagebox.showerror("Ошибка","Проверьте год и пробег.",parent=win);return
            self.db.add_car(brand.get(),model.get(),y,km);win.destroy();self.show("Мой гараж")
        self.primary(win,"Сохранить автомобиль",save,270).pack()

    def edit_car(self, car_id):
        car = next((item for item in self.db.cars() if item["id"] == car_id), None)
        if car is None:
            return
        win = ctk.CTkToplevel(self)
        win.title("Редактировать автомобиль")
        win.geometry("410x500")
        win.resizable(False, False)
        win.configure(fg_color=BG)
        win.transient(self)
        win.grab_set()

        ctk.CTkLabel(win, text="Редактировать автомобиль", text_color=BEIGE,
            font=ctk.CTkFont(size=21, weight="bold")).pack(pady=(22, 18))
        brand = ctk.StringVar(value=car["brand"])
        model = ctk.StringVar(value=car["model"])
        year = ctk.StringVar(value=str(car["year"] or ""))
        mileage = ctk.StringVar(value=str(car["mileage"]))

        def label(text):
            ctk.CTkLabel(win, text=text, text_color=MUTED).pack(anchor="w", padx=32)

        label("Марка")
        model_menu = None
        def change_brand(value):
            model_menu.configure(values=BRANDS[value])
            model.set(BRANDS[value][0])

        ctk.CTkOptionMenu(win, values=list(BRANDS), variable=brand,
            command=change_brand).pack(fill="x", padx=32, pady=(4, 11))
        label("Модель")
        model_menu = ctk.CTkOptionMenu(win, values=BRANDS[car["brand"]], variable=model)
        model_menu.pack(fill="x", padx=32, pady=(4, 11))
        label("Год выпуска")
        ctk.CTkEntry(win, textvariable=year, placeholder_text="Например, 2019").pack(
            fill="x", padx=32, pady=(4, 11))
        label("Текущий пробег, км")
        ctk.CTkEntry(win, textvariable=mileage).pack(fill="x", padx=32, pady=(4, 18))

        def save():
            try:
                km = int(mileage.get())
                y = int(year.get()) if year.get().strip() else None
                if km < 0 or (y is not None and not 1950 <= y <= date.today().year + 1):
                    raise ValueError
                if y is not None and not 1950 <= y <= date.today().year + 1:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Ошибка", "Проверьте год и пробег.", parent=win)
                return
            try:
                self.db.update_car(car_id, brand.get(), model.get(), y, km)
            except Exception as error:
                messagebox.showerror("Ошибка", str(error), parent=win)
                return
            win.destroy()
            self.show("Мой гараж")

        self.primary(win, "Сохранить изменения", save, 270).pack()

    def remove_car(self, car_id):
        car = next((item for item in self.db.cars() if item["id"] == car_id), None)
        if car is None:
            return
        answer = messagebox.askyesno(
            "Удалить автомобиль",
            f"Удалить {car['brand']} {car['model']} и все связанные записи обслуживания?"
        )
        if not answer:
            return
        self.db.delete_car(car_id)
        remaining = self.db.cars()
        self.selected_id = remaining[0]["id"] if remaining else None
        self.show("Мой гараж")

    def change_mileage(self,cid):
        car=next(c for c in self.db.cars() if c["id"]==cid)
        value=ctk.CTkInputDialog(title="Пробег",text=f"Новый пробег {car['brand']} {car['model']} (км):").get_input()
        if value is None:return
        try:
            km = int(value)
            self.db.set_mileage(cid, km)
        except (ValueError, AssertionError) as error:
            messagebox.showerror("Ошибка", str(error) or "Введите корректный пробег.")
            return
        self.show("Мой гараж")

    
    def ailments(self):
        self.heading(
            "Болячки автомобиля",
            "Узнайте о типичных неисправностях вашей модели"
        )

        cars = self.db.cars()

        if not cars:
            self.empty(
                "Нет автомобиля",
                "Сначала добавьте автомобиль в гараж.",
                self.add_car
            )
            return

        car = next(
            (c for c in cars if c["id"] == self.selected_id),
            cars[0]
        )

        self.selected_id = car["id"]

        hero = self.card()
        hero.pack(fill="x", pady=(5, 18))

        ctk.CTkLabel(
            hero,
            text="ВАШ АВТОМОБИЛЬ",
            text_color=BEIGE,
            font=ctk.CTkFont(size=10, weight="bold")
        ).pack(anchor="w", padx=22, pady=(20, 5))

        ctk.CTkLabel(
            hero,
            text=f"{car['brand']} {car['model']}",
            text_color=TEXT,
            font=ctk.CTkFont(size=25, weight="bold")
        ).pack(anchor="w", padx=22, pady=5)

        ctk.CTkLabel(
            hero,
            text=f"Год выпуска: {car['year'] or 'Не указан'}",
            text_color=MUTED
        ).pack(anchor="w", padx=22, pady=(0, 20))

        info = self.card()
        info.pack(fill="x", pady=7)

        ctk.CTkLabel(
            info,
            text="Типичные неисправности",
            text_color=TEXT,
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(anchor="w", padx=20, pady=(20, 8))

        ctk.CTkLabel(
            info,
            text=(
                "Здесь вы сможете изучить распространённые "
                "проблемы вашего автомобиля, узнать о слабых "
                "местах модели и почитать отзывы владельцев."
            ),
            text_color=MUTED,
            wraplength=650,
            justify="left"
        ).pack(anchor="w", padx=20, pady=(0, 18))

        def search_drom():
            query = (
                f"site:drom.ru {car['brand']} {car['model']} "
                f"болячки типичные неисправности"
            )
            url = "https://yandex.ru/search/?text=" + quote(query)
            webbrowser.open(url)

        def search_issues():
            query = (
                f"{car['brand']} {car['model']} "
                f"типичные неисправности отзывы владельцев"
            )
            url = "https://yandex.ru/search/?text=" + quote(query)
            webbrowser.open(url)

        self.primary(
            info,
            "Изучить болячки на Drom",
            search_drom,
            250
        ).pack(anchor="w", padx=20, pady=(0, 10))

        self.secondary(
            info,
            "Другие источники",
            search_issues,
            250
        ).pack(anchor="w", padx=20, pady=(0, 20))

        
    def auto_service(self):
        self.heading(
            "Автосервис",
            "Найдите подходящий сервис для вашего автомобиля"
        )

        cars = self.db.cars()

        if not cars:
            self.empty(
                "Нет автомобиля",
                "Добавьте машину в гараж, чтобы продолжить.",
                self.add_car
            )
            return

        car = next(
            (c for c in cars if c["id"] == self.selected_id),
            cars[0]
        )

        self.selected_id = car["id"]

        # Карточка автомобиля
        hero = self.card()
        hero.pack(fill="x", pady=(0, 18))

        ctk.CTkLabel(
            hero,
            text="ВАШ АВТОМОБИЛЬ",
            text_color=BEIGE,
            font=ctk.CTkFont(size=10, weight="bold")
        ).pack(anchor="w", padx=20, pady=(17, 5))

        ctk.CTkLabel(
            hero,
            text=f"{car['brand']} {car['model']}",
            text_color=TEXT,
            font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w", padx=20, pady=(0, 5))

        ctk.CTkLabel(
            hero,
            text=f"Пробег: {car['mileage']:,} км".replace(",", " "),
            text_color=MUTED
        ).pack(anchor="w", padx=20, pady=(0, 17))

        # Выбор автомобиля
        if len(cars) > 1:
            car_menu = ctk.CTkOptionMenu(
                hero,
                values=[
                    f"{c['id']} | {c['brand']} {c['model']}"
                    for c in cars
                ],
                command=lambda value: self.select_car(value)
            )
            car_menu.set(
                f"{car['id']} | {car['brand']} {car['model']}"
            )
            car_menu.pack(anchor="w", padx=20, pady=(0, 15))

        # Заголовок
        ctk.CTkLabel(
            self.area,
            text="ВЫБЕРИТЕ УСЛУГУ",
            text_color=MUTED,
            font=ctk.CTkFont(size=11, weight="bold")
        ).pack(anchor="w", pady=(0, 12))

        services = [
            ("🔧", "Автосервисы", "Ремонт и обслуживание", "автосервис"),
            ("🛞", "Шиномонтаж", "Замена и ремонт шин", "шиномонтаж"),
            ("🚿", "Автомойки", "Мойка и уход за кузовом", "автомойка"),
            ("⚙", "Диагностика", "Компьютерная диагностика", "диагностика авто"),
        ]

        grid = ctk.CTkFrame(
            self.area,
            fg_color="transparent"
        )
        grid.pack(fill="x")

        grid.grid_columnconfigure((0, 1), weight=1)

        def open_map(category):
            query = (
                f"{category} {car['brand']} {car['model']}"
            )
            url = "https://yandex.ru/maps/?text=" + quote(query)
            webbrowser.open(url)

        for index, (icon, title, description, category) in enumerate(services):

            card = self.card(grid)
            card.grid(
                row=index // 2,
                column=index % 2,
                sticky="nsew",
                padx=6,
                pady=6
            )

            ctk.CTkLabel(
                card,
                text=icon,
                text_color=BEIGE,
                font=ctk.CTkFont(size=29)
            ).pack(anchor="w", padx=17, pady=(15, 5))

            ctk.CTkLabel(
                card,
                text=title,
                text_color=TEXT,
                font=ctk.CTkFont(size=16, weight="bold")
            ).pack(anchor="w", padx=17)

            ctk.CTkLabel(
                card,
                text=description,
                text_color=MUTED,
                font=ctk.CTkFont(size=11)
            ).pack(anchor="w", padx=17, pady=(4, 12))

            self.primary(
                card,
                "Найти на карте",
                lambda cat=category: open_map(cat),
                165
            ).pack(anchor="w", padx=17, pady=(0, 16))

        # Нижняя информационная панель
        note = self.card()
        note.pack(fill="x", pady=(16, 5))

        ctk.CTkLabel(
            note,
            text="LAPKA MOTORS",
            text_color=BEIGE,
            font=ctk.CTkFont(size=11, weight="bold")
        ).pack(anchor="w", padx=17, pady=(13, 4))

        ctk.CTkLabel(
            note,
            text=(
                "Поиск выполняется через Яндекс Карты. "
                "Разрешите доступ к местоположению, "
                "чтобы удобнее находить сервисы рядом с вами."
            ),
            text_color=MUTED,
            wraplength=650,
            justify="left"
        ).pack(anchor="w", padx=17, pady=(0, 14))

    
    def car_profile(self, car_id):
        cars = self.db.cars()

        car = next(
            (c for c in cars if c["id"] == car_id),
            None
        )

        if car is None:
            return

        self.selected_id = car_id
        self.clear()

        # Верхняя панель
        top = ctk.CTkFrame(self.area, fg_color="transparent")
        top.pack(fill="x")

        self.secondary(
            top,
            "← Назад в гараж",
            lambda: self.show("Мой гараж"),
            150
        ).pack(side="left")

        self.heading(
            "Профиль автомобиля",
            "Подробная информация о вашем автомобиле"
        )

        # Главная карточка
        hero = ctk.CTkFrame(
            self.area,
            fg_color="#080808",
            corner_radius=18
        )
        hero.pack(fill="x", pady=(5, 16))

        ctk.CTkLabel(
            hero,
            text="LAPKA MOTORS  /  VEHICLE PROFILE",
            text_color=BEIGE,
            font=ctk.CTkFont(size=10, weight="bold")
        ).pack(anchor="w", padx=22, pady=(20, 8))

        ctk.CTkLabel(
            hero,
            text=f"{car['brand']} {car['model']}",
            text_color=TEXT,
            font=ctk.CTkFont(size=27, weight="bold")
        ).pack(anchor="w", padx=22, pady=5)

        photo_path = self.car_image_path(car)

        if photo_path.exists():
            with Image.open(photo_path) as source:
                photo = source.convert("RGB")

            self.profile_image = ctk.CTkImage(
                light_image=photo,
                dark_image=photo,
                size=(420, 190)
            )

            ctk.CTkLabel(
                hero,
                text="",
                image=self.profile_image
            ).pack(pady=12)

        else:
            ctk.CTkLabel(
                hero,
                text="ФОТОГРАФИЯ АВТОМОБИЛЯ",
                text_color="#77716A",
                font=ctk.CTkFont(size=12, weight="bold")
            ).pack(pady=35)

        # Характеристики
        stats = ctk.CTkFrame(
            self.area,
            fg_color="transparent"
        )
        stats.pack(fill="x", pady=5)

        for title, value in [
            ("МАРКА", car["brand"]),
            ("МОДЕЛЬ", car["model"]),
            ("ГОД ВЫПУСКА", str(car["year"] or "Не указан")),
            ("ПРОБЕГ", f"{car['mileage']:,} км".replace(",", " "))
        ]:
            tile = self.card(stats)
            tile.pack(side="left", fill="both", expand=True, padx=4)

            ctk.CTkLabel(
                tile,
                text=title,
                text_color=MUTED,
                font=ctk.CTkFont(size=9, weight="bold")
            ).pack(anchor="w", padx=12, pady=(14, 5))

            ctk.CTkLabel(
                tile,
                text=value,
                text_color=BEIGE,
                font=ctk.CTkFont(size=13, weight="bold")
            ).pack(anchor="w", padx=12, pady=(0, 14))

        # История обслуживания
        history = self.card()
        history.pack(fill="x", pady=16)

        ctk.CTkLabel(
            history,
            text="История обслуживания",
            text_color=TEXT,
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(anchor="w", padx=18, pady=(17, 10))

        records = self.db.records()

        car_records = [
            r for r in records
            if (
                r.get("car_id") == car_id
                if "car_id" in r
                else (
                    r["brand"] == car["brand"]
                    and r["model"] == car["model"]
                )
            )
        ]

        if car_records:
            for record in car_records[:5]:
                row = ctk.CTkFrame(
                    history,
                    fg_color=CARD2,
                    corner_radius=10
                )
                row.pack(fill="x", padx=13, pady=4)

                ctk.CTkLabel(
                    row,
                    text=f"◆  {record['service']}",
                    text_color=TEXT,
                    font=ctk.CTkFont(size=12, weight="bold")
                ).pack(anchor="w", padx=12, pady=(9, 3))

                ctk.CTkLabel(
                    row,
                    text=(
                        f"{record['date']}  •  "
                        f"{record['mileage']:,} км".replace(",", " ")
                    ),
                    text_color=MUTED,
                    font=ctk.CTkFont(size=10)
                ).pack(anchor="w", padx=12, pady=(0, 9))
        else:
            ctk.CTkLabel(
                history,
                text="История обслуживания пока пуста.",
                text_color=MUTED
            ).pack(anchor="w", padx=18, pady=(0, 18))

        # Действия
        actions = self.card()
        actions.pack(fill="x", pady=(0, 15))

        ctk.CTkLabel(
            actions,
            text="УПРАВЛЕНИЕ АВТОМОБИЛЕМ",
            text_color=BEIGE,
            font=ctk.CTkFont(size=10, weight="bold")
        ).pack(anchor="w", padx=17, pady=(15, 10))

        self.primary(
            actions,
            "＋ Добавить обслуживание",
            self.add_record,
            230
        ).pack(anchor="w", padx=17, pady=5)

        self.secondary(
            actions,
            "Изменить пробег",
            lambda: self.change_mileage(car_id),
            230
        ).pack(anchor="w", padx=17, pady=5)

        self.secondary(
            actions,
            "Редактировать автомобиль",
            lambda: self.edit_car(car_id),
            230
        ).pack(anchor="w", padx=17, pady=(5, 17))



    def service(self):
        self.heading("Обслуживание","История работ по всем автомобилям")
        self.primary(self.area,"＋ Добавить запись",self.add_record).pack(anchor="e",pady=(0,14))
        records=self.db.records()
        if not records:
            self.empty("История пока пуста","Добавьте первую запись: масло, ТО, заправку или другую процедуру.",self.add_record,"Добавить запись");return
        for r in records:
            p=self.card();p.pack(fill="x",pady=5)
            line=ctk.CTkFrame(p,fg_color="transparent");line.pack(fill="x",padx=16,pady=12)
            ctk.CTkLabel(line,text="◆",text_color=BEIGE).pack(side="left",padx=(0,12))
            info=ctk.CTkFrame(line,fg_color="transparent");info.pack(side="left",fill="x",expand=True)
            ctk.CTkLabel(info,text=r["service"],text_color=TEXT,font=ctk.CTkFont(size=12,weight="bold")).pack(anchor="w")
            ctk.CTkLabel(info,text=f"{r['brand']} {r['model']}  •  {r['date']}  •  {r['mileage']:,} км".replace(","," "),
                text_color=MUTED,font=ctk.CTkFont(size=10)).pack(anchor="w")
            self.secondary(line,"Удалить",lambda rid=r["id"]:self.delete_record(rid),85).pack(side="right")

    def add_record(self):
        cars=self.db.cars()
        if not cars:self.add_car();return
        win=ctk.CTkToplevel(self);win.title("Добавить запись");win.geometry("440x640")
        win.resizable(False,False);win.configure(fg_color=BG);win.transient(self);win.grab_set()
        ctk.CTkLabel(win,text="Новая запись",text_color=BEIGE,font=ctk.CTkFont(size=22,weight="bold")).pack(pady=(20,14))
        car_var=ctk.StringVar(value=f"{cars[0]['id']} | {cars[0]['brand']} {cars[0]['model']}")
        service=ctk.StringVar(value=SERVICES[0]);when=ctk.StringVar(value=date.today().strftime("%d.%m.%Y"))
        mileage=ctk.StringVar(value=str(cars[0]["mileage"]));days=ctk.StringVar(value="180")
        interval=ctk.StringVar(value="10000");note=ctk.StringVar()
        def label(s):ctk.CTkLabel(win,text=s,text_color=MUTED).pack(anchor="w",padx=30)
        label("Автомобиль")
        def update_km(_=None):
            cid=int(car_var.get().split("|")[0]);c=next(x for x in cars if x["id"]==cid);mileage.set(str(c["mileage"]))
        ctk.CTkOptionMenu(win,values=[f"{c['id']} | {c['brand']} {c['model']}" for c in cars],
            variable=car_var,command=update_km).pack(fill="x",padx=30,pady=(3,9))
        label("Процедура");ctk.CTkOptionMenu(win,values=SERVICES,variable=service).pack(fill="x",padx=30,pady=(3,9))
        for title,var in [("Дата (ДД.ММ.ГГГГ)",when),("Пробег при обслуживании, км",mileage),
            ("Интервал в днях (0 — отключить)",days),("Интервал в километрах (0 — отключить)",interval),("Комментарий",note)]:
            label(title);ctk.CTkEntry(win,textvariable=var).pack(fill="x",padx=30,pady=(3,9))
        def save():
            try:
                parsed=datetime.strptime(when.get().strip(),"%d.%m.%Y").date()
                km,dd,kk=int(mileage.get()),int(days.get()),int(interval.get())
                if min(km,dd,kk)<0:raise ValueError
                cid=int(car_var.get().split("|")[0])
            except ValueError:
                messagebox.showerror("Ошибка","Проверьте дату и числовые значения.",parent=win);return
            self.db.add_record(cid,service.get(),parsed.isoformat(),km,dd or None,kk or None,note.get().strip())
            win.destroy();self.show("Обслуживание")
        self.primary(win,"Сохранить запись",save,270).pack(pady=8)

    def delete_record(self,rid):
        if messagebox.askyesno("Удаление","Удалить запись обслуживания?"):
            self.db.delete_record(rid);self.service()

    def reminders(self):
        self.heading("Напоминания","Сроки обслуживания по датам и пробегу")
        cars=self.db.cars()
        if not cars:self.empty("Нет автомобилей","Сначала добавьте машину в гараж.",self.add_car);return
        for car in cars:
            due=self.db.due(car["id"],car["mileage"]);p=self.card();p.pack(fill="x",pady=6)
            ctk.CTkLabel(p,text=f"{car['brand']} {car['model']}",text_color=BEIGE,
                font=ctk.CTkFont(size=15,weight="bold")).pack(anchor="w",padx=17,pady=(14,6))
            if not due:ctk.CTkLabel(p,text="Нет процедур с заданными интервалами.",text_color=MUTED).pack(anchor="w",padx=17,pady=(0,14))
            for item in due:self.reminder_row(p,item)

    def settings(self):
        self.heading("Настройки","Параметры приложения Lapka Motors")
        for title,sub in [("Оформление","Тёмная тема, графитовые карточки и бежевые акценты."),
            ("Хранение данных","Данные хранятся локально на компьютере в базе SQLite.")]:
            p=self.card();p.pack(fill="x",pady=6)
            ctk.CTkLabel(p,text=title,text_color=TEXT,font=ctk.CTkFont(size=16,weight="bold")).pack(anchor="w",padx=18,pady=(17,4))
            ctk.CTkLabel(p,text=sub,text_color=MUTED).pack(anchor="w",padx=18,pady=(0,17))

print("ПРОВЕРКА: дошли до запуска main.py")
if __name__ == "__main__":
    print("ПРОВЕРКА: проверяем авторизацию")

    user = get_current_user()
    print("Пользователь:", user)

    if user is None:
        print("ПРОВЕРКА: открываем окно входа")
        auth_window = AuthWindow()
        auth_window.mainloop()

        if auth_window.authenticated:
            print("ПРОВЕРКА: запускаем приложение")
            LapkaApp().mainloop()
    else:
        print("ПРОВЕРКА: пользователь уже авторизован")
        LapkaApp().mainloop()