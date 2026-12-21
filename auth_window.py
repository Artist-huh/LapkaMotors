import customtkinter as ctk
from tkinter import messagebox

from data import db_api


class AuthWindow(ctk.CTk):

  def __init__(self):
    super().__init__()

    self.authenticated = False
    self.current_user = None

    self.title("Lapka Auto — Авторизация")
    self.geometry("440x610")
    self.resizable(False, False)

    self.configure(fg_color="#111111")
    ctk.set_appearance_mode("dark")

    self.container = ctk.CTkFrame(
        self, fg_color="#1B1B1B", corner_radius=20
    )
    self.container.pack(fill="both", expand=True, padx=25, pady=25)

    self.build_login_interface()

  def _clear_container(self):
    for widget in self.container.winfo_children():
      widget.destroy()

  def _add_header(self, title_text: str):
    ctk.CTkLabel(
        self.container,
        text="LAPKA AUTO",
        font=("Arial", 30, "bold"),
        text_color="#D6C3A5",
    ).pack(pady=(28, 5))

    ctk.CTkLabel(
        self.container,
        text="Твой автомобиль. Под твоим контролем.",
        font=("Arial", 12),
        text_color="#999999",
    ).pack(pady=(0, 24))

    ctk.CTkLabel(
        self.container,
        text=title_text,
        font=("Arial", 21, "bold"),
        text_color="#FFFFFF",
    ).pack(pady=(0, 16))

  def _add_footer(self):
    ctk.CTkLabel(
        self.container,
        text="Ваши данные доступны на любом компьютере",
        font=("Arial", 10),
        text_color="#777777",
    ).pack(side="bottom", pady=16)

  # =====================================================
  # ЭКРАН ВХОДА
  # =====================================================
  def build_login_interface(self):
    self._clear_container()
    self._add_header("Вход в аккаунт")

    self.login_entry = ctk.CTkEntry(
        self.container,
        width=320,
        height=45,
        placeholder_text="Имя",
        corner_radius=10,
    )
    self.login_entry.pack(pady=8)

    self.password_entry = ctk.CTkEntry(
        self.container,
        width=320,
        height=45,
        placeholder_text="Пароль",
        show="*",
        corner_radius=10,
    )
    self.password_entry.pack(pady=8)

    ctk.CTkButton(
        self.container,
        text="ВОЙТИ",
        width=320,
        height=45,
        corner_radius=10,
        fg_color="#C8B28F",
        hover_color="#A9916D",
        text_color="#111111",
        font=("Arial", 14, "bold"),
        command=self.login,
    ).pack(pady=(20, 10))

    ctk.CTkButton(
        self.container,
        text="Создать аккаунт",
        width=320,
        height=40,
        corner_radius=10,
        fg_color="#333333",
        hover_color="#444444",
        text_color="#FFFFFF",
        command=self.build_register_interface,
    ).pack(pady=5)

    self._add_footer()

  # =====================================================
  # ЭКРАН РЕГИСТРАЦИИ
  # =====================================================
  def build_register_interface(self):
    self._clear_container()
    self._add_header("Создание аккаунта")

    self.reg_username_entry = ctk.CTkEntry(
        self.container,
        width=320,
        height=42,
        placeholder_text="Имя *",
        corner_radius=10,
    )
    self.reg_username_entry.pack(pady=6)

    self.reg_password_entry = ctk.CTkEntry(
        self.container,
        width=320,
        height=42,
        placeholder_text="Пароль (от 4 символов) *",
        show="*",
        corner_radius=10,
    )
    self.reg_password_entry.pack(pady=6)

    ctk.CTkButton(
        self.container,
        text="ЗАРЕГИСТРИРОВАТЬСЯ",
        width=320,
        height=45,
        corner_radius=10,
        fg_color="#C8B28F",
        hover_color="#A9916D",
        text_color="#111111",
        font=("Arial", 13, "bold"),
        command=self.register,
    ).pack(pady=(18, 8))

    ctk.CTkButton(
        self.container,
        text="← Назад ко входу",
        fg_color="transparent",
        hover_color="#292929",
        text_color="#C8B28F",
        command=self.build_login_interface,
    ).pack(pady=6)

    self._add_footer()

  # =====================================================
  # ОБРАБОТЧИКИ ДЕЙСТВИЙ
  # =====================================================
  def login(self):
    username = self.login_entry.get().strip()
    password = self.password_entry.get()

    if not username or not password:
      messagebox.showwarning("Внимание", "Введите имя и пароль.", parent=self)
      return

    result = db_api.login_user(username, password)
    if result.get("ok"):
      self.current_user = result.get("user")
      self.authenticated = True
      self.quit()
      self.destroy()
    else:
      messagebox.showerror(
          "Ошибка входа",
          result.get("error", "Неверное имя или пароль."),
          parent=self,
      )

  def register(self):
    username = self.reg_username_entry.get().strip()
    password = self.reg_password_entry.get()

    result = db_api.register_user(
        username=username,
        password=password,
    )

    if result.get("ok"):
      self.current_user = result.get("user")
      self.authenticated = True
      messagebox.showinfo(
          "Регистрация",
          "Аккаунт успешно создан!",
          parent=self,
      )
      self.quit()
      self.destroy()
    else:
      messagebox.showerror(
          "Ошибка регистрации",
          result.get("error", "Проверьте введённые данные."),
          parent=self,
      )


AuthWindows = AuthWindow