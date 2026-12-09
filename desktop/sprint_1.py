import sys
from pathlib import Path

_DESKTOP_DIR = Path(__file__).resolve().parent
if str(_DESKTOP_DIR) not in sys.path:
    sys.path.insert(0, str(_DESKTOP_DIR))

import sqlite3
from datetime import date, datetime, timedelta
from tkinter import filedialog

import customtkinter as ctk

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None

from desktop_core.clash_policies import detect_clashes
from desktop_core.database import Database
from desktop_core.planner import (
    ITEM_TYPES,
    AuthValidationError,
    PlannerError,
    calculate_total_effort,
    evaluate_workload,
    format_hours,
    validate_effort_input,
    validate_login_inputs,
    validate_registration_inputs,
)
from desktop_core.schedule_io import (
    build_default_sample_csv,
    parse_shared_schedule_csv,
    parse_shared_schedule_json,
)
from desktop_core.study_plan import generate_study_plan

# Warm Charcoal, Forest Sage & Terracotta Palette (non-AI editorial theme)
FONT_FAMILY = "Segoe UI"
BG_APP = "#161614"
BG_SIDEBAR = "#1C1C19"
BG_SURFACE = "#23231F"
BG_ELEVATED = "#2B2B26"
BG_INPUT = "#141412"
BG_HOVER = "#31312B"
BG_NAV_ACTIVE = "#22332B"

BORDER_SUBTLE = "#33332D"
BORDER_INPUT = "#424239"
BORDER_TODAY = "#2F8F6B"
BORDER_CLASH = "#B84A39"

TEXT_PRIMARY = "#F4F1EA"
TEXT_SECONDARY = "#B5B0A4"
TEXT_MUTED = "#7E7A70"

ACCENT = "#2F8F6B"
ACCENT_HOVER = "#257356"
ACCENT_SOFT = "#1C382D"
ACCENT_TEXT = "#7FD8B4"

DANGER = "#C24135"
DANGER_HOVER = "#9E3329"
DANGER_BG = "#2D1C19"
DANGER_BORDER = "#B84A39"
DANGER_TEXT = "#F4A296"

SUCCESS = "#3E8E63"
SUCCESS_BTN = "#2F7A52"
SUCCESS_HOVER = "#256141"
SUCCESS_TEXT = "#8FD6AC"

WARNING_TEXT = "#F2C572"
WARNING_BG = "#2A2215"
WARNING_BTN = "#B7791F"
WARNING_HOVER = "#976316"

NEUTRAL_BTN = "#34342E"
NEUTRAL_HOVER = "#42423A"

BADGE_EXAM = "#B84A39"
BADGE_ASSIGN = "#3D6B82"
BADGE_DONE = "#4A4A42"


ASSETS_DIR = Path(__file__).resolve().parent / "assets"


def ui_font(size: int, bold: bool = False) -> tuple:
    return (FONT_FAMILY, size, "bold" if bold else "normal")


def load_ctk_image(
    filename: str,
    size: tuple[int, int],
) -> ctk.CTkImage | None:
    if Image is None:
        return None
    img_path = ASSETS_DIR / filename
    if not img_path.exists():
        return None
    try:
        pil_img = Image.open(img_path)
        return ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=size)
    except OSError:
        return None


def make_badge(
    parent,
    text: str,
    fg_color: str,
    text_color: str = "#FFFFFF",
    size: int = 10,
) -> ctk.CTkLabel:
    return ctk.CTkLabel(
        parent,
        text=text,
        fg_color=fg_color,
        text_color=text_color,
        corner_radius=6,
        font=ui_font(size, bold=True),
        padx=8,
        pady=2,
    )


def make_card(
    parent,
    fg_color: str = BG_SURFACE,
    border_color: str = BORDER_SUBTLE,
    corner_radius: int = 12,
    border_width: int = 1,
) -> ctk.CTkFrame:
    return ctk.CTkFrame(
        parent,
        fg_color=fg_color,
        border_width=border_width,
        border_color=border_color,
        corner_radius=corner_radius,
    )


def styled_entry(
    parent,
    placeholder: str = "",
    width: int = 200,
    show: str = "",
) -> ctk.CTkEntry:
    kwargs = {
        "placeholder_text": placeholder,
        "width": width,
        "height": 38,
        "corner_radius": 9,
        "fg_color": BG_INPUT,
        "border_color": BORDER_INPUT,
        "border_width": 1,
        "text_color": TEXT_PRIMARY,
        "placeholder_text_color": TEXT_MUTED,
        "font": ui_font(13),
    }
    if show:
        kwargs["show"] = show
    return ctk.CTkEntry(parent, **kwargs)


def action_btn(
    parent,
    text: str,
    command=None,
    variant: str = "primary",
    width: int = 110,
    height: int = 36,
) -> ctk.CTkButton:
    styles = {
        "primary": (ACCENT, ACCENT_HOVER, "#FFFFFF"),
        "secondary": (NEUTRAL_BTN, NEUTRAL_HOVER, TEXT_PRIMARY),
        "danger": (DANGER, DANGER_HOVER, "#FFFFFF"),
        "success": (SUCCESS_BTN, SUCCESS_HOVER, "#FFFFFF"),
        "warning": (WARNING_BTN, WARNING_HOVER, "#FFFFFF"),
    }
    fg, hover, txt_col = styles[variant]
    return ctk.CTkButton(
        parent,
        text=text,
        command=command,
        width=width,
        height=height,
        corner_radius=9,
        fg_color=fg,
        hover_color=hover,
        text_color=txt_col,
        font=ui_font(13, bold=True),
    )


class AuthFrame(ctk.CTkFrame):
    def __init__(self, master, on_success):
        super().__init__(master, fg_color=BG_APP)
        self.db = master.db
        self.on_success = on_success
        self._show_pw = False

        shell = make_card(
            self,
            fg_color=BG_SURFACE,
            border_color=BORDER_SUBTLE,
            corner_radius=18,
        )
        shell.pack(expand=True, padx=32, pady=24)
        shell.grid_rowconfigure(0, weight=1)
        shell.grid_columnconfigure(0, minsize=350)

        # Left Hero Panel with editorial illustration
        hero = ctk.CTkFrame(
            shell,
            corner_radius=14,
            fg_color=BG_SIDEBAR,
        )
        hero.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=12)

        hero_inner = ctk.CTkFrame(hero, fg_color="transparent", width=330)
        hero_inner.pack(expand=True, fill="both", padx=28, pady=24)

        self._hero_img = load_ctk_image("auth_hero.jpg", (185, 185))
        if self._hero_img is not None:
            img_frame = make_card(
                hero_inner,
                fg_color=BG_SIDEBAR,
                border_color=BORDER_SUBTLE,
                corner_radius=14,
            )
            img_frame.pack(anchor="center", pady=(0, 16))
            ctk.CTkLabel(
                img_frame,
                text="",
                image=self._hero_img,
            ).pack(padx=5, pady=5)

        make_badge(
            hero_inner,
            "DEADLINE & EXAM PLANNER",
            ACCENT_SOFT,
            ACCENT_TEXT,
            size=10,
        ).pack(anchor="w", pady=(0, 8))
        ctk.CTkLabel(
            hero_inner,
            text="Stay ahead of every\nexam & deadline.",
            font=ui_font(21, bold=True),
            text_color=TEXT_PRIMARY,
            justify="left",
        ).pack(anchor="w", pady=(0, 10))

        highlights = [
            "Automatic same-day exam clash warnings",
            "2-day overload detection (> 3 deadlines)",
            "Weekly effort totals & study-plan blocks",
        ]
        for line in highlights:
            ctk.CTkLabel(
                hero_inner,
                text=f"•  {line}",
                font=ui_font(12),
                text_color=TEXT_SECONDARY,
                justify="left",
            ).pack(anchor="w", pady=2)

        # Right Form Panel
        form_panel = ctk.CTkFrame(
            shell,
            width=430,
            fg_color="transparent",
        )
        form_panel.grid(row=0, column=1, sticky="nsew", padx=32, pady=26)

        brand_hdr = ctk.CTkFrame(form_panel, fg_color="transparent")
        brand_hdr.pack(fill="x", pady=(4, 16))
        self._logo_img = load_ctk_image("app_logo.jpg", (38, 38))
        if self._logo_img is not None:
            ctk.CTkLabel(
                brand_hdr,
                text="",
                image=self._logo_img,
            ).pack(side="left", padx=(0, 12))
        title_col = ctk.CTkFrame(brand_hdr, fg_color="transparent")
        title_col.pack(side="left")
        ctk.CTkLabel(
            title_col,
            text="Welcome back",
            font=ui_font(24, bold=True),
            text_color=TEXT_PRIMARY,
        ).pack(anchor="w")
        self.subtitle_lbl = ctk.CTkLabel(
            title_col,
            text="Sign in to access your academic planner",
            text_color=TEXT_SECONDARY,
            font=ui_font(12),
        )
        self.subtitle_lbl.pack(anchor="w")

        self.mode = ctk.CTkSegmentedButton(
            form_panel,
            values=["Login", "Register"],
            command=self.change_mode,
            height=38,
            corner_radius=9,
            fg_color=BG_INPUT,
            selected_color=ACCENT,
            selected_hover_color=ACCENT_HOVER,
            unselected_color=BG_INPUT,
            unselected_hover_color=BG_HOVER,
            font=ui_font(13, bold=True),
        )
        self.mode.set("Login")
        self.mode.pack(fill="x", pady=(0, 14))

        self.form_box = ctk.CTkFrame(form_panel, fg_color="transparent")
        self.form_box.pack(fill="x")

        self.name_lbl = ctk.CTkLabel(
            self.form_box,
            text="Full Name",
            font=ui_font(11, bold=True),
            text_color=TEXT_SECONDARY,
        )
        self.name_entry = styled_entry(
            self.form_box,
            "e.g. Eng Hager",
            width=366,
        )

        self.email_lbl = ctk.CTkLabel(
            self.form_box,
            text="Email Address",
            font=ui_font(11, bold=True),
            text_color=TEXT_SECONDARY,
        )
        self.email_entry = styled_entry(
            self.form_box,
            "student@university.edu",
            width=366,
        )

        self.password_lbl = ctk.CTkLabel(
            self.form_box,
            text="Password",
            font=ui_font(11, bold=True),
            text_color=TEXT_SECONDARY,
        )
        self.pw_row = ctk.CTkFrame(self.form_box, fg_color="transparent")
        self.password_entry = styled_entry(
            self.pw_row,
            "Enter password",
            width=292,
            show="*",
        )
        self.password_entry.pack(side="left", fill="x", expand=True)
        self.toggle_pw_btn = action_btn(
            self.pw_row,
            "Show",
            command=self._toggle_password,
            variant="secondary",
            width=66,
            height=38,
        )
        self.toggle_pw_btn.pack(side="left", padx=(8, 0))

        self.confirm_lbl = ctk.CTkLabel(
            self.form_box,
            text="Confirm Password",
            font=ui_font(11, bold=True),
            text_color=TEXT_SECONDARY,
        )
        self.confirm_entry = styled_entry(
            self.form_box,
            "Re-enter password",
            width=366,
            show="*",
        )

        self._field_widgets = {
            "name": self.name_entry,
            "email": self.email_entry,
            "password": self.password_entry,
            "confirm_password": self.confirm_entry,
        }
        for widget in self._field_widgets.values():
            widget.bind("<Return>", lambda _e: self.handle_submit())
            widget.bind(
                "<KeyRelease>",
                lambda _e, w=widget: w.configure(border_color=BORDER_INPUT),
            )

        self.error_box = make_card(
            form_panel,
            fg_color=DANGER_BG,
            border_color=DANGER_BORDER,
            corner_radius=9,
        )
        self.message = ctk.CTkLabel(
            self.error_box,
            text="",
            text_color=DANGER_TEXT,
            font=ui_font(12, bold=True),
            wraplength=340,
            justify="left",
        )
        self.message.pack(anchor="w", padx=12, pady=8)

        self.submit_btn = action_btn(
            form_panel,
            "Log in",
            command=self.handle_submit,
            variant="primary",
            width=366,
            height=42,
        )
        self.change_mode("Login")

    def _toggle_password(self) -> None:
        self._show_pw = not self._show_pw
        mask = "" if self._show_pw else "*"
        self.password_entry.configure(show=mask)
        self.confirm_entry.configure(show=mask)
        self.toggle_pw_btn.configure(text="Hide" if self._show_pw else "Show")

    def _reset_errors(self) -> None:
        for widget in self._field_widgets.values():
            widget.configure(border_color=BORDER_INPUT)
        self.error_box.pack_forget()
        self.message.configure(text="")

    def _show_error(self, msg: str, fields: tuple[str, ...] = ()) -> None:
        self._reset_errors()
        for idx, name in enumerate(fields):
            widget = self._field_widgets.get(name)
            if widget is not None:
                widget.configure(border_color=BORDER_CLASH)
                if idx == 0:
                    widget.focus_set()
        self.message.configure(text=msg)
        self.error_box.pack(fill="x", pady=(6, 4), before=self.submit_btn)

    def change_mode(self, mode: str) -> None:
        for w in (
            self.name_lbl,
            self.name_entry,
            self.email_lbl,
            self.email_entry,
            self.password_lbl,
            self.pw_row,
            self.confirm_lbl,
            self.confirm_entry,
        ):
            w.pack_forget()
        self.error_box.pack_forget()
        self.submit_btn.pack_forget()

        if mode == "Register":
            self.subtitle_lbl.configure(
                text="Create an account (password min. 6 chars)"
            )
            self.name_lbl.pack(anchor="w", pady=(2, 3))
            self.name_entry.pack(fill="x", pady=(0, 9))
            self.submit_btn.configure(text="Create account")
        else:
            self.subtitle_lbl.configure(
                text="Sign in to access your academic planner"
            )
            self.submit_btn.configure(text="Log in")

        self.email_lbl.pack(anchor="w", pady=(2, 3))
        self.email_entry.pack(fill="x", pady=(0, 9))
        self.password_lbl.pack(anchor="w", pady=(2, 3))
        self.pw_row.pack(fill="x", pady=(0, 9))

        if mode == "Register":
            self.confirm_lbl.pack(anchor="w", pady=(2, 3))
            self.confirm_entry.pack(fill="x", pady=(0, 6))

        self.submit_btn.pack(fill="x", pady=(10, 4))
        self._reset_errors()

    def handle_submit(self) -> None:
        self._reset_errors()
        email = self.email_entry.get()
        password = self.password_entry.get()

        if self.mode.get() == "Register":
            name = self.name_entry.get()
            confirm = self.confirm_entry.get()
            try:
                clean_name, clean_email, clean_pw = validate_registration_inputs(
                    name,
                    email,
                    password,
                    confirm_password=confirm,
                )
            except AuthValidationError as err:
                self._show_error(str(err), (err.field,))
                return
            try:
                self.db.register(clean_name, clean_email, clean_pw)
                user = self.db.login(clean_email, clean_pw)
            except sqlite3.IntegrityError:
                self._show_error(
                    "An account with this email already exists. Try logging in.",
                    ("email",),
                )
                return
            except sqlite3.Error:
                self._show_error(
                    "Could not create account right now. Please try again."
                )
                return
            if user:
                self.on_success(user)
            else:
                self._show_error(
                    "Account created, but auto-login failed. Please log in."
                )
            return

        try:
            clean_email, clean_pw = validate_login_inputs(email, password)
        except AuthValidationError as err:
            self._show_error(str(err), (err.field,))
            return

        try:
            user = self.db.login(clean_email, clean_pw)
        except sqlite3.Error:
            self._show_error("Unable to sign in right now. Please try again.")
            return

        if user:
            self.on_success(user)
        else:
            self._show_error(
                "Email or password is incorrect.",
                ("email", "password"),
            )


class PlannerFrame(ctk.CTkFrame):
    def __init__(self, master, user):
        super().__init__(master, fg_color=BG_APP)
        self.db: Database = master.db
        self.user_id, self.user_name = user
        self.week_start = date.today() - timedelta(days=date.today().weekday())
        self.current_page = "Calendar"
        self.deadline_filter = "All"
        self.editing_item_id: int | None = None
        self.login_banner_dismissed = False

        sidebar = ctk.CTkFrame(
            self,
            width=254,
            corner_radius=0,
            fg_color=BG_SIDEBAR,
        )
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        divider = ctk.CTkFrame(self, width=1, corner_radius=0, fg_color=BORDER_SUBTLE)
        divider.pack(side="left", fill="y")

        brand_box = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand_box.pack(fill="x", padx=16, pady=(22, 14))
        self._sidebar_logo = load_ctk_image("app_logo.jpg", (34, 34))
        if self._sidebar_logo is not None:
            ctk.CTkLabel(
                brand_box,
                text="",
                image=self._sidebar_logo,
            ).pack(side="left", padx=(0, 10))
        brand_txt = ctk.CTkFrame(brand_box, fg_color="transparent")
        brand_txt.pack(side="left")
        ctk.CTkLabel(
            brand_txt,
            text="Academic Planner",
            font=ui_font(17, bold=True),
            text_color=TEXT_PRIMARY,
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand_txt,
            text="Deadline & Exam Workspace",
            font=ui_font(10),
            text_color=TEXT_MUTED,
        ).pack(anchor="w")

        user_card = make_card(
            sidebar,
            fg_color=BG_SURFACE,
            border_color=BORDER_SUBTLE,
            corner_radius=12,
        )
        user_card.pack(fill="x", padx=16, pady=(0, 18))
        initials = "".join(p[0].upper() for p in self.user_name.split()[:2]) or "S"
        avatar = ctk.CTkLabel(
            user_card,
            text=initials,
            width=36,
            height=36,
            corner_radius=18,
            fg_color=ACCENT_SOFT,
            text_color=ACCENT_TEXT,
            font=ui_font(13, bold=True),
        )
        avatar.pack(side="left", padx=(10, 10), pady=10)
        u_info = ctk.CTkFrame(user_card, fg_color="transparent")
        u_info.pack(side="left", fill="x", expand=True, pady=8)
        ctk.CTkLabel(
            u_info,
            text=self.user_name,
            font=ui_font(13, bold=True),
            text_color=TEXT_PRIMARY,
            anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            u_info,
            text="Student Workspace",
            font=ui_font(11),
            text_color=TEXT_MUTED,
            anchor="w",
        ).pack(anchor="w")

        ctk.CTkLabel(
            sidebar,
            text="WORKSPACE",
            font=ui_font(10, bold=True),
            text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=20, pady=(0, 6))

        self.nav_buttons: dict[str, ctk.CTkButton] = {}
        self.nav_indicators: dict[str, ctk.CTkFrame] = {}
        nav_items = [
            ("Dashboard", "Academic Dashboard"),
            ("Calendar", "Weekly Calendar"),
            ("Courses", "Courses & Import"),
            ("Deadlines", "Assignments & Exams"),
            ("StudyPlan", "Study-Plan Generator"),
            ("Reminders", "Reminders"),
        ]
        for key, label in nav_items:
            row = ctk.CTkFrame(sidebar, fg_color="transparent")
            row.pack(fill="x", padx=12, pady=2)
            indicator = ctk.CTkFrame(
                row,
                width=4,
                height=24,
                corner_radius=2,
                fg_color="transparent",
            )
            indicator.pack(side="left", padx=(0, 6))
            btn = ctk.CTkButton(
                row,
                text=label,
                anchor="w",
                height=38,
                corner_radius=9,
                fg_color="transparent",
                hover_color=BG_HOVER,
                text_color=TEXT_SECONDARY,
                font=ui_font(13, bold=True),
                command=lambda p=key: self.show_page(p),
            )
            btn.pack(side="left", fill="x", expand=True)
            self.nav_buttons[key] = btn
            self.nav_indicators[key] = indicator

        footer = ctk.CTkFrame(sidebar, fg_color="transparent")
        footer.pack(side="bottom", fill="x", padx=16, pady=18)

        self.next_up_card = make_card(
            footer,
            fg_color=BG_SURFACE,
            border_color=BORDER_SUBTLE,
            corner_radius=11,
        )
        self.next_up_card.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(
            self.next_up_card,
            text="NEXT DEADLINE",
            font=ui_font(9, bold=True),
            text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=12, pady=(9, 2))
        self.next_up_title = ctk.CTkLabel(
            self.next_up_card,
            text="No upcoming items",
            font=ui_font(12, bold=True),
            text_color=TEXT_PRIMARY,
            wraplength=192,
            justify="left",
        )
        self.next_up_title.pack(anchor="w", padx=12)
        self.next_up_meta = ctk.CTkLabel(
            self.next_up_card,
            text="Schedule is clear",
            font=ui_font(11),
            text_color=TEXT_SECONDARY,
        )
        self.next_up_meta.pack(anchor="w", padx=12, pady=(1, 10))

        action_btn(
            footer,
            "Log out",
            command=master.show_auth,
            variant="danger",
            height=38,
        ).pack(fill="x")

        self.main_area = ctk.CTkFrame(self, fg_color="transparent")
        self.main_area.pack(
            side="left",
            fill="both",
            expand=True,
            padx=26,
            pady=22,
        )

        self.alert_strip = ctk.CTkFrame(
            self.main_area,
            fg_color="transparent",
            height=0,
        )

        self.content = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.content.pack(fill="both", expand=True)

        self.refresh_sidebar_badges()
        self.render_top_alert_strip()
        self.show_page("Calendar")

    def refresh_sidebar_badges(self) -> None:
        reminders = self.db.get_active_reminders(self.user_id)
        count = reminders["total_count"]
        label = f"Reminders ({count})" if count > 0 else "Reminders"
        self.nav_buttons["Reminders"].configure(text=label)

        for key, btn in self.nav_buttons.items():
            indicator = self.nav_indicators[key]
            if key == self.current_page:
                indicator.configure(fg_color=ACCENT)
                btn.configure(
                    fg_color=BG_NAV_ACTIVE,
                    hover_color=BG_NAV_ACTIVE,
                    text_color=ACCENT_TEXT,
                )
            else:
                indicator.configure(fg_color="transparent")
                btn.configure(
                    fg_color="transparent",
                    hover_color=BG_HOVER,
                    text_color=TEXT_SECONDARY,
                )

        today_iso = date.today().isoformat()
        pending = [
            i
            for i in self.db.get_items(self.user_id)
            if not i["completed"] and i["due_date"] >= today_iso
        ]
        if pending:
            nxt = pending[0]
            days = (date.fromisoformat(nxt["due_date"]) - date.today()).days
            when = "Due today" if days == 0 else (
                "Tomorrow" if days == 1 else f"In {days} days"
            )
            self.next_up_title.configure(text=nxt["title"])
            self.next_up_meta.configure(
                text=f"{nxt['course']} • {when}",
                text_color=WARNING_TEXT if days <= 1 else TEXT_SECONDARY,
            )
        else:
            self.next_up_title.configure(text="All caught up")
            self.next_up_meta.configure(
                text="No upcoming deadlines",
                text_color=TEXT_MUTED,
            )

    def render_top_alert_strip(self) -> None:
        for widget in self.alert_strip.winfo_children():
            widget.destroy()
        if self.login_banner_dismissed:
            self.alert_strip.pack_forget()
            return

        reminders = self.db.get_active_reminders(self.user_id)
        clashes = detect_clashes(self.db.get_items(self.user_id))
        urgent_parts = []
        if clashes:
            urgent_parts.append(f"{len(clashes)} schedule clash(es)")
        if reminders["overdue"]:
            urgent_parts.append(f"{len(reminders['overdue'])} overdue")
        if reminders["due_today"]:
            urgent_parts.append(f"{len(reminders['due_today'])} due today")
        if reminders["upcoming"]:
            days_lead = reminders["reminder_days"]
            urgent_parts.append(
                f"{len(reminders['upcoming'])} due within {days_lead}d"
            )
        if not urgent_parts:
            self.alert_strip.pack_forget()
            return

        self.alert_strip.pack(fill="x", before=self.content)
        banner = make_card(
            self.alert_strip,
            fg_color=DANGER_BG,
            border_color=DANGER_BORDER,
            corner_radius=11,
        )
        banner.pack(fill="x", pady=(0, 14))
        make_badge(banner, "ALERT", BADGE_EXAM).pack(side="left", padx=(12, 8), pady=9)
        ctk.CTkLabel(
            banner,
            text="Heads up: " + "  •  ".join(urgent_parts),
            text_color="#FBE9E7",
            font=ui_font(13, bold=True),
        ).pack(side="left", padx=4, pady=9)

        def dismiss() -> None:
            self.login_banner_dismissed = True
            self.render_top_alert_strip()

        action_btn(
            banner,
            "Dismiss",
            command=dismiss,
            variant="secondary",
            width=76,
            height=28,
        ).pack(side="right", padx=(4, 12), pady=9)

        action_btn(
            banner,
            "View Reminders",
            command=lambda: self.show_page("Reminders"),
            variant="danger",
            width=126,
            height=28,
        ).pack(side="right", padx=4, pady=9)

    def clear_content(self) -> None:
        for widget in self.content.winfo_children():
            widget.destroy()

    def _page_header(
        self,
        title: str,
        subtitle: str = "",
    ) -> ctk.CTkFrame:
        header = ctk.CTkFrame(self.content, fg_color="transparent")
        header.pack(fill="x", pady=(0, 14))
        left = ctk.CTkFrame(header, fg_color="transparent")
        left.pack(side="left")
        ctk.CTkLabel(
            left,
            text=title,
            font=ui_font(25, bold=True),
            text_color=TEXT_PRIMARY,
        ).pack(anchor="w")
        if subtitle:
            ctk.CTkLabel(
                left,
                text=subtitle,
                font=ui_font(12),
                text_color=TEXT_SECONDARY,
            ).pack(anchor="w", pady=(2, 0))
        return header

    def show_page(self, page: str) -> None:
        self.current_page = page
        self.refresh_sidebar_badges()
        if page == "Dashboard":
            self.show_dashboard()
        elif page == "Calendar":
            self.show_calendar()
        elif page == "Courses":
            self.show_courses()
        elif page == "Deadlines":
            self.show_deadlines()
        elif page == "StudyPlan":
            self.show_study_plan()
        elif page == "Reminders":
            self.show_reminders()

    def show_dashboard(self) -> None:
        self.clear_content()
        summary = self.db.get_dashboard_summary(self.user_id)

        header = self._page_header(
            "Academic Dashboard",
            "Live overview of courses, workload, and schedule clashes",
        )
        action_btn(
            header,
            "Open Weekly Calendar",
            command=lambda: self.show_page("Calendar"),
            variant="primary",
            width=175,
            height=36,
        ).pack(side="right", anchor="center")

        kpi_grid = ctk.CTkFrame(self.content, fg_color="transparent")
        kpi_grid.pack(fill="x", pady=(0, 14))
        cards = [
            (
                "REGISTERED COURSES",
                str(summary["courses_count"]),
                f"{summary['pending_exams']} active exam(s)  •  "
                f"{summary['pending_assignments']} assignment(s)",
                TEXT_SECONDARY,
                BADGE_ASSIGN,
            ),
            (
                "WEEKLY WORKLOAD",
                format_hours(summary["weekly_workload"]),
                summary["workload_status"],
                summary["workload_color"],
                WARNING_BTN,
            ),
            (
                "REMAINING WORKLOAD",
                format_hours(summary["remaining_workload"]),
                f"{format_hours(summary['completed_workload'])} completed "
                f"({summary['completed_items']} item(s))",
                SUCCESS_TEXT,
                ACCENT,
            ),
            (
                "CLASH WARNINGS",
                str(len(summary["clashes"])),
                "Action needed!"
                if summary["clashes"]
                else "No schedule clashes",
                DANGER_TEXT if summary["clashes"] else SUCCESS_TEXT,
                DANGER if summary["clashes"] else SUCCESS,
            ),
        ]
        for idx, (title, val, sub, col, stripe) in enumerate(cards):
            kpi_grid.grid_columnconfigure(idx, weight=1, uniform="kpi")
            card = make_card(kpi_grid, fg_color=BG_SURFACE, corner_radius=12)
            card.grid(row=0, column=idx, padx=5, pady=2, sticky="nsew")
            ctk.CTkFrame(card, height=3, fg_color=stripe, corner_radius=2).pack(
                fill="x",
                padx=14,
                pady=(12, 8),
            )
            ctk.CTkLabel(
                card,
                text=title,
                text_color=TEXT_MUTED,
                font=ui_font(10, bold=True),
            ).pack(anchor="w", padx=14)
            ctk.CTkLabel(
                card,
                text=val,
                font=ui_font(28, bold=True),
                text_color=TEXT_PRIMARY,
            ).pack(anchor="w", padx=14, pady=(2, 2))
            ctk.CTkLabel(
                card,
                text=sub,
                text_color=col,
                font=ui_font(11, bold=True),
                wraplength=190,
                justify="left",
            ).pack(anchor="w", padx=14, pady=(0, 14))

        body_scroll = ctk.CTkScrollableFrame(
            self.content,
            fg_color="transparent",
            corner_radius=12,
        )
        body_scroll.pack(fill="both", expand=True)

        if summary["clashes"]:
            ctk.CTkLabel(
                body_scroll,
                text=f"! Clash Warnings ({len(summary['clashes'])})",
                text_color=DANGER_TEXT,
                font=ui_font(15, bold=True),
            ).pack(anchor="w", padx=4, pady=(4, 6))
            for clash in summary["clashes"]:
                c_box = make_card(
                    body_scroll,
                    fg_color=DANGER_BG,
                    border_color=DANGER_BORDER,
                    corner_radius=11,
                )
                c_box.pack(fill="x", padx=2, pady=4)
                ctk.CTkLabel(
                    c_box,
                    text=clash.message,
                    text_color="#FBE9E7",
                    font=ui_font(13),
                    wraplength=760,
                    justify="left",
                ).pack(side="left", padx=14, pady=12)
                action_btn(
                    c_box,
                    "View Week",
                    command=lambda d=clash.start_date: self.jump_to_date(d),
                    variant="danger",
                    width=96,
                    height=30,
                ).pack(side="right", padx=14, pady=10)

        ctk.CTkLabel(
            body_scroll,
            text="Upcoming Deadlines & Exams",
            font=ui_font(15, bold=True),
            text_color=TEXT_PRIMARY,
        ).pack(anchor="w", padx=4, pady=(12, 6))

        if not summary["upcoming_items"]:
            empty = make_card(body_scroll, fg_color=BG_SURFACE, corner_radius=12)
            empty.pack(fill="x", padx=2, pady=4)
            ctk.CTkLabel(
                empty,
                text="No upcoming uncompleted deadlines scheduled.",
                text_color=TEXT_SECONDARY,
                font=ui_font(13),
            ).pack(pady=28)
            return

        for item in summary["upcoming_items"]:
            row = make_card(body_scroll, fg_color=BG_SURFACE, corner_radius=11)
            row.pack(fill="x", padx=2, pady=4)
            is_exam = item["item_type"] == "Exam"
            make_badge(
                row,
                item["item_type"].upper(),
                BADGE_EXAM if is_exam else BADGE_ASSIGN,
            ).pack(side="left", padx=(14, 10), pady=12)
            ctk.CTkLabel(
                row,
                text=item["title"],
                font=ui_font(14, bold=True),
                text_color=TEXT_PRIMARY,
            ).pack(side="left", padx=4)
            eff = item["effort"] or format_hours(item["effort_hours"])
            ctk.CTkLabel(
                row,
                text=f"{item['course']}  •  Due {item['due_date']}  •  {eff}",
                text_color=TEXT_SECONDARY,
                font=ui_font(12),
            ).pack(side="right", padx=14)

    def show_calendar(self) -> None:
        self.clear_content()
        header = self._page_header(
            "Weekly Calendar",
            "Inspect weekly deadlines, total estimated effort & clash days",
        )

        nav = ctk.CTkFrame(header, fg_color="transparent")
        nav.pack(side="right", anchor="center")
        action_btn(
            nav,
            "←",
            command=lambda: self.move_week(-7),
            variant="secondary",
            width=42,
            height=34,
        ).pack(side="left", padx=3)
        action_btn(
            nav,
            "Today",
            command=self.go_today,
            variant="primary",
            width=76,
            height=34,
        ).pack(side="left", padx=3)
        action_btn(
            nav,
            "→",
            command=lambda: self.move_week(7),
            variant="secondary",
            width=42,
            height=34,
        ).pack(side="left", padx=3)

        week_end = self.week_start + timedelta(days=6)
        all_items = self.db.get_items(self.user_id)
        all_clashes = detect_clashes(all_items)

        start_iso = self.week_start.isoformat()
        end_iso = week_end.isoformat()
        week_items = [
            item
            for item in all_items
            if start_iso <= item["due_date"] <= end_iso
        ]
        week_clashes = [
            c
            for c in all_clashes
            if not (c.end_date < self.week_start or c.start_date > week_end)
        ]
        future_other = [
            c
            for c in all_clashes
            if c not in week_clashes and c.end_date >= date.today()
        ]

        summary_bar = make_card(
            self.content,
            fg_color=BG_SURFACE,
            corner_radius=12,
        )
        summary_bar.pack(fill="x", pady=(0, 12))

        range_txt = (
            f"{self.week_start.strftime('%b %d')} – "
            f"{week_end.strftime('%b %d, %Y')}"
        )
        ctk.CTkLabel(
            summary_bar,
            text=range_txt,
            font=ui_font(15, bold=True),
            text_color=TEXT_PRIMARY,
        ).pack(side="left", padx=(16, 10), pady=12)

        exam_count = sum(1 for i in week_items if i["item_type"] == "Exam")
        assign_count = sum(1 for i in week_items if i["item_type"] != "Exam")
        make_badge(
            summary_bar,
            f"{exam_count} Exam(s)  •  {assign_count} Assignment(s)",
            BG_ELEVATED,
            TEXT_SECONDARY,
            size=11,
        ).pack(side="left", padx=4)

        weekly_effort = calculate_total_effort(week_items, include_completed=True)
        remaining = calculate_total_effort(week_items, include_completed=False)
        status_text, status_color = evaluate_workload(remaining)

        ctk.CTkLabel(
            summary_bar,
            text=f"({status_text})",
            text_color=status_color,
            font=ui_font(13, bold=True),
        ).pack(side="right", padx=(4, 16), pady=12)

        effort_text = f"Week's Total Estimated Effort: {format_hours(weekly_effort)}"
        if remaining != weekly_effort:
            effort_text += f" ({format_hours(remaining)} active)"
        ctk.CTkLabel(
            summary_bar,
            text=effort_text,
            font=ui_font(14, bold=True),
            text_color=TEXT_PRIMARY,
        ).pack(side="right", padx=6, pady=12)

        clashing_days: set[date] = set()
        if week_clashes:
            clash_box = make_card(
                self.content,
                fg_color=DANGER_BG,
                border_color=DANGER_BORDER,
                corner_radius=11,
            )
            clash_box.pack(fill="x", pady=(0, 12))
            ctk.CTkLabel(
                clash_box,
                text=f"! Clash Warning ({len(week_clashes)} detected this week)",
                text_color=DANGER_TEXT,
                font=ui_font(14, bold=True),
            ).pack(anchor="w", padx=16, pady=(10, 4))
            for clash in week_clashes:
                clashing_days.update(clash.affected_dates)
                ctk.CTkLabel(
                    clash_box,
                    text=f"• {clash.message}",
                    text_color="#FBE9E7",
                    font=ui_font(12),
                    wraplength=880,
                    justify="left",
                ).pack(anchor="w", padx=20, pady=(0, 6))
        elif future_other:
            next_clash = future_other[0]
            hint_box = make_card(
                self.content,
                fg_color=WARNING_BG,
                border_color=WARNING_BTN,
                corner_radius=11,
            )
            hint_box.pack(fill="x", pady=(0, 12))
            next_fmt = next_clash.start_date.strftime("%b %d, %Y")
            ctk.CTkLabel(
                hint_box,
                text=(
                    f"! {len(future_other)} clash(es) detected in upcoming weeks "
                    f"(next on {next_fmt})."
                ),
                text_color=WARNING_TEXT,
                font=ui_font(12, bold=True),
            ).pack(side="left", padx=14, pady=8)
            action_btn(
                hint_box,
                "Jump to Clash Week",
                command=lambda d=next_clash.start_date: self.jump_to_date(d),
                variant="warning",
                width=150,
                height=28,
            ).pack(side="right", padx=12, pady=8)

        by_day = {self.week_start + timedelta(days=i): [] for i in range(7)}
        for item in week_items:
            due = date.fromisoformat(item["due_date"])
            if due in by_day:
                by_day[due].append(item)

        grid = make_card(self.content, fg_color=BG_SIDEBAR, corner_radius=14)
        grid.pack(fill="both", expand=True)
        grid.grid_rowconfigure(0, weight=1)

        today = date.today()
        for day_index, (day, items) in enumerate(by_day.items()):
            is_clash_day = day in clashing_days
            is_today = day == today
            border_w = 2 if (is_clash_day or is_today) else 1
            border_c = (
                BORDER_CLASH
                if is_clash_day
                else (BORDER_TODAY if is_today else BORDER_SUBTLE)
            )
            col_bg = "#261A18" if is_clash_day else BG_SURFACE

            column = ctk.CTkFrame(
                grid,
                fg_color=col_bg,
                corner_radius=11,
                border_width=border_w,
                border_color=border_c,
            )
            column.grid(row=0, column=day_index, padx=4, pady=6, sticky="nsew")
            grid.grid_columnconfigure(day_index, weight=1, uniform="day_col")

            day_label = day.strftime("%a").upper() + (" • TODAY" if is_today else "")
            ctk.CTkLabel(
                column,
                text=day_label,
                text_color=ACCENT_TEXT if is_today else TEXT_MUTED,
                font=ui_font(10, bold=True),
            ).pack(pady=(12, 0))
            ctk.CTkLabel(
                column,
                text=str(day.day),
                font=ui_font(22, bold=True),
                text_color=TEXT_PRIMARY,
            ).pack(pady=(0, 2))

            day_hours = calculate_total_effort(items, include_completed=False)
            ctk.CTkLabel(
                column,
                text=f"{format_hours(day_hours)} effort" if day_hours > 0 else "0h",
                text_color=DANGER_TEXT if is_clash_day else TEXT_MUTED,
                font=ui_font(11),
            ).pack(pady=(0, 8))

            ctk.CTkFrame(
                column,
                height=1,
                fg_color=BORDER_SUBTLE,
            ).pack(fill="x", padx=10, pady=(0, 8))

            if not items:
                ctk.CTkLabel(
                    column,
                    text="—",
                    text_color=TEXT_MUTED,
                    font=ui_font(14),
                ).pack(pady=14)

            for item in items:
                is_exam = item["item_type"] == "Exam"
                is_done = bool(item["completed"])
                if is_done:
                    stripe_color = BADGE_DONE
                    tag_bg = BADGE_DONE
                    tag_fg = TEXT_SECONDARY
                elif is_exam:
                    stripe_color = BADGE_EXAM
                    tag_bg = "#3D1D18"
                    tag_fg = DANGER_TEXT
                else:
                    stripe_color = BADGE_ASSIGN
                    tag_bg = "#1D2F3A"
                    tag_fg = "#9ECAE0"

                card = make_card(
                    column,
                    fg_color=BG_ELEVATED,
                    border_color=BORDER_SUBTLE,
                    corner_radius=9,
                )
                card.pack(fill="x", padx=6, pady=3)

                stripe = ctk.CTkFrame(
                    card,
                    width=4,
                    fg_color=stripe_color,
                    corner_radius=2,
                )
                stripe.pack(side="left", fill="y", padx=(4, 6), pady=6)

                body = ctk.CTkFrame(card, fg_color="transparent")
                body.pack(side="left", fill="both", expand=True, padx=(0, 6), pady=6)

                badge = "✓ DONE" if is_done else ("EXAM" if is_exam else "TASK")
                suffix = f" • {item['effort']}" if item["effort"] else ""
                ctk.CTkLabel(
                    body,
                    text=f"{badge}{suffix}",
                    fg_color=tag_bg,
                    text_color=tag_fg,
                    corner_radius=5,
                    font=ui_font(9, bold=True),
                    padx=6,
                    pady=1,
                ).pack(anchor="w", pady=(0, 3))
                ctk.CTkLabel(
                    body,
                    text=item["title"],
                    font=ui_font(12, bold=True),
                    text_color=TEXT_MUTED if is_done else TEXT_PRIMARY,
                    wraplength=104,
                    justify="left",
                ).pack(anchor="w")
                ctk.CTkLabel(
                    body,
                    text=item["course"],
                    text_color=TEXT_SECONDARY,
                    font=ui_font(10),
                    wraplength=104,
                    justify="left",
                ).pack(anchor="w", pady=(1, 0))

    def move_week(self, days: int) -> None:
        self.week_start += timedelta(days=days)
        self.show_calendar()

    def go_today(self) -> None:
        self.week_start = date.today() - timedelta(days=date.today().weekday())
        self.show_calendar()

    def jump_to_date(self, target_date: date) -> None:
        self.week_start = target_date - timedelta(days=target_date.weekday())
        self.show_page("Calendar")

    def show_courses(self) -> None:
        self.clear_content()
        editing_course_id: list[int | None] = [None]

        self._page_header(
            "My Courses & Shared Schedule",
            "Register courses with unique codes or import/export shared schedules",
        )

        form = make_card(self.content, fg_color=BG_SURFACE, corner_radius=12)
        form.pack(fill="x", pady=(0, 12))
        code_entry = styled_entry(form, "Course code (e.g. SET312)", width=185)
        code_entry.pack(side="left", padx=(14, 6), pady=14)
        name_entry = styled_entry(
            form,
            "Course name (e.g. Agile Software Engineering)",
            width=285,
        )
        name_entry.pack(side="left", padx=6, pady=14)

        message = ctk.CTkLabel(form, text="", font=ui_font(12, bold=True))
        message.pack(side="left", padx=10)

        save_course_btn = action_btn(form, "Add Course", variant="primary", width=116)
        save_course_btn.pack(side="right", padx=(6, 14))
        cancel_course_btn = action_btn(
            form,
            "Cancel",
            variant="secondary",
            width=76,
        )

        def reset_course_form() -> None:
            editing_course_id[0] = None
            code_entry.delete(0, "end")
            name_entry.delete(0, "end")
            save_course_btn.configure(text="Add Course")
            cancel_course_btn.pack_forget()

        def start_edit_course(course: dict) -> None:
            editing_course_id[0] = course["id"]
            code_entry.delete(0, "end")
            code_entry.insert(0, course["code"])
            name_entry.delete(0, "end")
            name_entry.insert(0, course["name"])
            save_course_btn.configure(text="Save Course")
            cancel_course_btn.pack(side="right", padx=4)
            message.configure(
                text=f"Editing '{course['code']}'...",
                text_color=ACCENT_TEXT,
            )

        cancel_course_btn.configure(
            command=lambda: (reset_course_form(), message.configure(text=""))
        )

        def save_course() -> None:
            try:
                if editing_course_id[0] is not None:
                    self.db.update_course(
                        self.user_id,
                        editing_course_id[0],
                        code=code_entry.get(),
                        name=name_entry.get(),
                    )
                    done_msg = "Course updated."
                else:
                    self.db.register_course(
                        self.user_id,
                        code=code_entry.get(),
                        name=name_entry.get(),
                    )
                    done_msg = "Course added."
            except PlannerError as err:
                message.configure(text=str(err), text_color=DANGER_TEXT)
                return
            reset_course_form()
            message.configure(text=done_msg, text_color=SUCCESS_TEXT)
            render_courses()

        save_course_btn.configure(command=save_course)
        code_entry.bind("<Return>", lambda _e: save_course())
        name_entry.bind("<Return>", lambda _e: save_course())

        share_card = make_card(self.content, fg_color=BG_SURFACE, corner_radius=12)
        share_card.pack(fill="x", pady=(0, 12))

        left_info = ctk.CTkFrame(share_card, fg_color="transparent")
        left_info.pack(side="left", padx=16, pady=12)
        ctk.CTkLabel(
            left_info,
            text="Shared Class Schedule (CSV / JSON)",
            font=ui_font(14, bold=True),
            text_color=TEXT_PRIMARY,
        ).pack(anchor="w")
        share_status = ctk.CTkLabel(
            left_info,
            text="Import a shared schedule from classmates or export yours.",
            text_color=TEXT_SECONDARY,
            font=ui_font(12),
        )
        share_status.pack(anchor="w")

        btn_box = ctk.CTkFrame(share_card, fg_color="transparent")
        btn_box.pack(side="right", padx=14, pady=12)

        def handle_import_result(summary: dict, source_label: str) -> None:
            clashes = summary["clash_count"]
            clash_note = (
                f" ! {clashes} clash(es) detected!"
                if clashes > 0
                else " No clashes."
            )
            share_status.configure(
                text=(
                    f"Imported {source_label}: +{summary['added_items']} item(s), "
                    f"+{summary['added_courses']} course(s) "
                    f"({summary['skipped_items']} skipped).{clash_note}"
                ),
                text_color=WARNING_TEXT if clashes > 0 else SUCCESS_TEXT,
            )
            self.login_banner_dismissed = False
            self.refresh_sidebar_badges()
            self.render_top_alert_strip()
            render_courses()

        def import_from_file() -> None:
            file_path = filedialog.askopenfilename(
                title="Select Shared Class Schedule",
                filetypes=[
                    ("Schedule files", "*.csv *.json"),
                    ("CSV files", "*.csv"),
                    ("JSON files", "*.json"),
                ],
            )
            if not file_path:
                return
            try:
                path_obj = Path(file_path)
                content = path_obj.read_text(encoding="utf-8-sig")
                if path_obj.suffix.lower() == ".json":
                    parsed = parse_shared_schedule_json(content)
                else:
                    parsed = parse_shared_schedule_csv(content)
                summary = self.db.import_schedule_items(self.user_id, parsed)
                handle_import_result(summary, path_obj.name)
            except Exception as exc:
                share_status.configure(
                    text=f"Import error: {exc}",
                    text_color=DANGER_TEXT,
                )

        def load_sample_schedule() -> None:
            try:
                csv_text = build_default_sample_csv()
                parsed = parse_shared_schedule_csv(csv_text)
                summary = self.db.import_schedule_items(self.user_id, parsed)
                handle_import_result(summary, "Demo Schedule")
            except Exception as exc:
                share_status.configure(
                    text=f"Sample import error: {exc}",
                    text_color=DANGER_TEXT,
                )

        def export_to_file() -> None:
            file_path = filedialog.asksaveasfilename(
                title="Export Shared Schedule CSV",
                defaultextension=".csv",
                initialfile="shared_class_schedule.csv",
                filetypes=[("CSV files", "*.csv")],
            )
            if not file_path:
                return
            self.db.export_schedule(self.user_id, destination=file_path)
            share_status.configure(
                text=f"Schedule exported to {Path(file_path).name}.",
                text_color=SUCCESS_TEXT,
            )

        action_btn(
            btn_box,
            "Import File",
            command=import_from_file,
            variant="primary",
            width=110,
            height=34,
        ).pack(side="left", padx=4)
        action_btn(
            btn_box,
            "Load Demo Schedule",
            command=load_sample_schedule,
            variant="success",
            width=155,
            height=34,
        ).pack(side="left", padx=4)
        action_btn(
            btn_box,
            "Export CSV",
            command=export_to_file,
            variant="secondary",
            width=105,
            height=34,
        ).pack(side="left", padx=4)

        list_frame = ctk.CTkScrollableFrame(
            self.content,
            fg_color="transparent",
            corner_radius=12,
        )
        list_frame.pack(fill="both", expand=True)

        def delete_course(cid: int) -> None:
            self.db.delete_course(self.user_id, cid)
            self.refresh_sidebar_badges()
            self.render_top_alert_strip()
            render_courses()

        def render_courses() -> None:
            for widget in list_frame.winfo_children():
                widget.destroy()
            summaries = self.db.get_course_summaries(self.user_id)
            if not summaries:
                empty = make_card(list_frame, fg_color=BG_SURFACE, corner_radius=12)
                empty.pack(fill="x", pady=6)
                ctk.CTkLabel(
                    empty,
                    text="No courses yet. Add a course above or import a schedule.",
                    text_color=TEXT_SECONDARY,
                    font=ui_font(13),
                ).pack(pady=32)
                return
            for c in summaries:
                row = make_card(list_frame, fg_color=BG_SURFACE, corner_radius=11)
                row.pack(fill="x", pady=4)
                make_badge(
                    row,
                    c["code"],
                    ACCENT_SOFT,
                    ACCENT_TEXT,
                    size=11,
                ).pack(side="left", padx=(14, 10), pady=12)
                ctk.CTkLabel(
                    row,
                    text=c["name"],
                    font=ui_font(15, bold=True),
                    text_color=TEXT_PRIMARY,
                ).pack(side="left", padx=4, pady=12)
                action_btn(
                    row,
                    "Drop",
                    command=lambda cid=c["id"]: delete_course(cid),
                    variant="danger",
                    width=70,
                    height=30,
                ).pack(side="right", padx=(4, 14), pady=10)
                action_btn(
                    row,
                    "Edit",
                    command=lambda item=c: start_edit_course(item),
                    variant="secondary",
                    width=64,
                    height=30,
                ).pack(side="right", padx=4, pady=10)
                stats = (
                    f"{c['exams_count']} Exam(s)  •  "
                    f"{c['assignments_count']} Assignment(s)  •  "
                    f"{format_hours(c['total_hours'])} total effort"
                )
                ctk.CTkLabel(
                    row,
                    text=stats,
                    text_color=TEXT_SECONDARY,
                    font=ui_font(12),
                ).pack(side="right", padx=12)

        render_courses()

    def show_deadlines(self) -> None:
        self.clear_content()
        self.editing_item_id = None

        self._page_header(
            "Assignments & Exams",
            "Create, edit, filter, and track completion across your courses",
        )

        courses = self.db.get_courses(self.user_id)
        if not courses:
            empty_box = make_card(self.content, fg_color=BG_SURFACE, corner_radius=12)
            empty_box.pack(fill="x", pady=16)
            ctk.CTkLabel(
                empty_box,
                text="Add a course first before creating assignments or exams.",
                text_color=TEXT_SECONDARY,
                font=ui_font(13),
            ).pack(pady=(26, 12))
            action_btn(
                empty_box,
                "Go to Courses & Import",
                command=lambda: self.show_page("Courses"),
                variant="primary",
                width=195,
            ).pack(pady=(0, 26))
            return

        form = make_card(self.content, fg_color=BG_SURFACE, corner_radius=12)
        form.pack(fill="x", pady=(0, 10))
        form.grid_columnconfigure(1, weight=2)
        form.grid_columnconfigure(2, weight=1)

        captions = ["TYPE", "TITLE", "COURSE", "DUE DATE", "EFFORT"]
        for idx, cap in enumerate(captions):
            ctk.CTkLabel(
                form,
                text=cap,
                font=ui_font(9, bold=True),
                text_color=TEXT_MUTED,
            ).grid(
                row=0,
                column=idx,
                padx=(14 if idx == 0 else 6, 6),
                pady=(10, 2),
                sticky="w",
            )

        type_seg = ctk.CTkSegmentedButton(
            form,
            values=list(ITEM_TYPES),
            width=172,
            height=38,
            corner_radius=9,
            fg_color=BG_INPUT,
            selected_color=ACCENT,
            selected_hover_color=ACCENT_HOVER,
            unselected_color=BG_INPUT,
            unselected_hover_color=BG_HOVER,
            font=ui_font(12, bold=True),
        )
        type_seg.set("Assignment")
        type_seg.grid(row=1, column=0, padx=(14, 6), pady=(0, 12), sticky="w")

        title_entry = styled_entry(form, "Title (e.g. Midterm Exam)", width=210)
        title_entry.grid(row=1, column=1, padx=6, pady=(0, 12), sticky="ew")

        course_names = [name for _, name in courses]
        course_menu = ctk.CTkOptionMenu(
            form,
            values=course_names,
            width=180,
            height=38,
            corner_radius=9,
            fg_color=BG_INPUT,
            button_color=NEUTRAL_BTN,
            button_hover_color=NEUTRAL_HOVER,
            font=ui_font(12),
        )
        course_menu.grid(row=1, column=2, padx=6, pady=(0, 12), sticky="ew")

        due_entry = styled_entry(form, "YYYY-MM-DD", width=116)
        due_entry.insert(0, date.today().isoformat())
        due_entry.grid(row=1, column=3, padx=6, pady=(0, 12))

        effort_entry = styled_entry(form, "e.g. 4h", width=96)
        effort_entry.grid(row=1, column=4, padx=6, pady=(0, 12))

        action_btn_w = action_btn(form, "Add Item", variant="primary", width=102)
        action_btn_w.grid(row=1, column=5, padx=(6, 10), pady=(0, 12))

        cancel_edit_btn = action_btn(form, "Cancel", variant="secondary", width=70)

        message = ctk.CTkLabel(
            form,
            text="",
            wraplength=880,
            font=ui_font(12, bold=True),
        )

        def set_form_msg(txt: str, color: str = DANGER_TEXT) -> None:
            message.configure(text=txt, text_color=color)
            if txt:
                message.grid(
                    row=2,
                    column=0,
                    columnspan=7,
                    pady=(0, 10),
                    padx=14,
                    sticky="w",
                )
            else:
                message.grid_forget()

        filter_bar = ctk.CTkFrame(self.content, fg_color="transparent")
        filter_bar.pack(fill="x", pady=(2, 8))
        ctk.CTkLabel(
            filter_bar,
            text="FILTER",
            text_color=TEXT_MUTED,
            font=ui_font(10, bold=True),
        ).pack(side="left", padx=(4, 10))

        filter_values = [
            "All",
            "Assignments",
            "Exams",
            "Clashes Only",
            "Pending",
            "Completed",
        ]
        filter_seg = ctk.CTkSegmentedButton(
            filter_bar,
            values=filter_values,
            height=34,
            corner_radius=9,
            fg_color=BG_SURFACE,
            selected_color=ACCENT,
            selected_hover_color=ACCENT_HOVER,
            unselected_color=BG_SURFACE,
            unselected_hover_color=BG_HOVER,
            font=ui_font(12, bold=True),
        )
        filter_seg.set(self.deadline_filter)
        filter_seg.pack(side="left")

        clash_summary_lbl = ctk.CTkLabel(
            filter_bar,
            text="",
            text_color=DANGER_TEXT,
            font=ui_font(12, bold=True),
        )
        clash_summary_lbl.pack(side="right", padx=8)

        list_frame = ctk.CTkScrollableFrame(
            self.content,
            fg_color="transparent",
            corner_radius=12,
        )
        list_frame.pack(fill="both", expand=True)

        def reset_form() -> None:
            self.editing_item_id = None
            type_seg.set("Assignment")
            title_entry.delete(0, "end")
            due_entry.delete(0, "end")
            due_entry.insert(0, date.today().isoformat())
            effort_entry.delete(0, "end")
            action_btn_w.configure(text="Add Item")
            cancel_edit_btn.grid_forget()

        def load_item_for_edit(item: dict) -> None:
            self.editing_item_id = item["id"]
            type_seg.set(item["item_type"])
            title_entry.delete(0, "end")
            title_entry.insert(0, item["title"])
            if item["course"] in course_names:
                course_menu.set(item["course"])
            due_entry.delete(0, "end")
            due_entry.insert(0, item["due_date"])
            effort_entry.delete(0, "end")
            hrs_txt = (
                f"{item['effort_hours']:g}"
                if item["effort_hours"]
                else item["effort"]
            )
            effort_entry.insert(0, hrs_txt)
            action_btn_w.configure(text="Save")
            cancel_edit_btn.grid(row=1, column=6, padx=(0, 14), pady=(0, 12))
            set_form_msg(f"Editing '{item['title']}'...", ACCENT_TEXT)

        cancel_edit_btn.configure(
            command=lambda: (reset_form(), set_form_msg(""))
        )

        def save_item() -> None:
            title = title_entry.get().strip()
            due_raw = due_entry.get().strip()
            course_name = course_menu.get()
            item_type = type_seg.get()
            course_id = next(cid for cid, cname in courses if cname == course_name)

            if not title:
                set_form_msg("Enter a title for the assignment or exam.")
                return
            try:
                parsed_due = datetime.strptime(due_raw, "%Y-%m-%d").date()
            except ValueError:
                set_form_msg("Use a valid date in YYYY-MM-DD format.")
                return
            try:
                hours, effort_label = validate_effort_input(effort_entry.get())
            except PlannerError as err:
                set_form_msg(str(err))
                return

            if self.editing_item_id is not None:
                target_id = self.editing_item_id
                self.db.update_item(
                    self.user_id,
                    target_id,
                    course_id,
                    title,
                    parsed_due.isoformat(),
                    effort_label,
                    item_type,
                    hours,
                )
                verb = "updated"
            else:
                target_id = self.db.add_item(
                    self.user_id,
                    course_id,
                    title,
                    parsed_due.isoformat(),
                    effort_label,
                    item_type=item_type,
                    effort_hours=hours,
                )
                verb = "added"

            reset_form()
            self.login_banner_dismissed = False
            self.refresh_sidebar_badges()
            self.render_top_alert_strip()

            clashes = detect_clashes(self.db.get_items(self.user_id))
            item_clashes = [c for c in clashes if target_id in c.item_ids]
            if item_clashes:
                set_form_msg(
                    f"{item_type} {verb} — ! {item_clashes[0].message}",
                    WARNING_TEXT,
                )
            else:
                due_iso = parsed_due.isoformat()
                set_form_msg(
                    f"{item_type} {verb} ({effort_label} on {due_iso}).",
                    SUCCESS_TEXT,
                )
            render_items()

        action_btn_w.configure(command=save_item)

        def on_filter_change(choice: str) -> None:
            self.deadline_filter = choice
            render_items()

        filter_seg.configure(command=on_filter_change)

        def toggle_done(item_id: int, var: ctk.BooleanVar) -> None:
            self.db.toggle_item_completed(self.user_id, item_id, var.get())
            self.refresh_sidebar_badges()
            self.render_top_alert_strip()
            render_items()

        def remove_item(item_id: int) -> None:
            if self.editing_item_id == item_id:
                reset_form()
            self.db.delete_item(self.user_id, item_id)
            self.refresh_sidebar_badges()
            self.render_top_alert_strip()
            render_items()

        def render_items() -> None:
            for widget in list_frame.winfo_children():
                widget.destroy()
            all_items = self.db.get_items(self.user_id)
            clashes = detect_clashes(all_items)
            clashing_ids: set[int] = set()
            for c in clashes:
                clashing_ids.update(c.item_ids)

            if clashes:
                clash_summary_lbl.configure(
                    text=f"! {len(clashes)} active clash(es)",
                    text_color=DANGER_TEXT,
                )
            else:
                clash_summary_lbl.configure(
                    text="✓ No clashes",
                    text_color=SUCCESS_TEXT,
                )

            choice = self.deadline_filter
            filtered = []
            for item in all_items:
                if choice == "Assignments" and item["item_type"] != "Assignment":
                    continue
                if choice == "Exams" and item["item_type"] != "Exam":
                    continue
                if choice == "Clashes Only" and item["id"] not in clashing_ids:
                    continue
                if choice == "Pending" and item["completed"]:
                    continue
                if choice == "Completed" and not item["completed"]:
                    continue
                filtered.append(item)

            if not filtered:
                empty = make_card(list_frame, fg_color=BG_SURFACE, corner_radius=12)
                empty.pack(fill="x", pady=6)
                ctk.CTkLabel(
                    empty,
                    text="No matching assignments or exams.",
                    text_color=TEXT_SECONDARY,
                    font=ui_font(13),
                ).pack(pady=30)
                return

            for item in filtered:
                in_clash = item["id"] in clashing_ids and not item["completed"]
                row = make_card(
                    list_frame,
                    fg_color=DANGER_BG if in_clash else BG_SURFACE,
                    border_color=BORDER_CLASH if in_clash else BORDER_SUBTLE,
                    corner_radius=11,
                )
                row.pack(fill="x", pady=4)

                done_var = ctk.BooleanVar(value=bool(item["completed"]))
                ctk.CTkCheckBox(
                    row,
                    text="",
                    width=24,
                    corner_radius=6,
                    fg_color=ACCENT,
                    hover_color=ACCENT_HOVER,
                    variable=done_var,
                    command=lambda iid=item["id"], v=done_var: toggle_done(iid, v),
                ).pack(side="left", padx=(14, 4), pady=12)

                is_exam = item["item_type"] == "Exam"
                make_badge(
                    row,
                    item["item_type"].upper(),
                    BADGE_EXAM if is_exam else BADGE_ASSIGN,
                ).pack(side="left", padx=6)

                if in_clash:
                    make_badge(
                        row,
                        "! CLASH",
                        WARNING_BTN,
                        "#FEF3C7",
                    ).pack(side="left", padx=4)

                suffix = " (Completed)" if item["completed"] else ""
                ctk.CTkLabel(
                    row,
                    text=f"{item['title']}{suffix}",
                    font=ui_font(14, bold=True),
                    text_color=TEXT_MUTED if item["completed"] else TEXT_PRIMARY,
                ).pack(side="left", padx=10, pady=12)

                action_btn(
                    row,
                    "Delete",
                    command=lambda iid=item["id"]: remove_item(iid),
                    variant="danger",
                    width=68,
                    height=30,
                ).pack(side="right", padx=(4, 14), pady=10)

                action_btn(
                    row,
                    "Edit",
                    command=lambda it=item: load_item_for_edit(it),
                    variant="secondary",
                    width=60,
                    height=30,
                ).pack(side="right", padx=4, pady=10)

                effort_str = item["effort"] or format_hours(item["effort_hours"])
                meta = (
                    f"{item['course']}  •  Due {item['due_date']}  •  "
                    f"Effort: {effort_str}"
                )
                ctk.CTkLabel(
                    row,
                    text=meta,
                    text_color=TEXT_SECONDARY,
                    font=ui_font(12),
                ).pack(side="right", padx=12)

        render_items()

    def show_study_plan(self) -> None:
        self.clear_content()
        self._page_header(
            "Study-Plan Generator",
            "Distributes effort across days, prioritizing early exam revision",
        )

        saved_cap, _ = self.db.get_user_preferences(self.user_id)

        controls = make_card(self.content, fg_color=BG_SURFACE, corner_radius=12)
        controls.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            controls,
            text="Daily study capacity (hrs/day):",
            text_color=TEXT_SECONDARY,
            font=ui_font(13),
        ).pack(side="left", padx=(16, 8), pady=14)
        cap_entry = styled_entry(controls, "", width=80)
        cap_entry.insert(0, f"{saved_cap:g}")
        cap_entry.pack(side="left", padx=(0, 16), pady=14)

        ctk.CTkLabel(
            controls,
            text="Horizon:",
            text_color=TEXT_SECONDARY,
            font=ui_font(13),
        ).pack(side="left", padx=(4, 8))
        horizon_menu = ctk.CTkOptionMenu(
            controls,
            values=["Next 14 Days", "Next 30 Days", "All Upcoming"],
            width=148,
            height=38,
            corner_radius=9,
            fg_color=BG_INPUT,
            button_color=NEUTRAL_BTN,
            button_hover_color=NEUTRAL_HOVER,
            font=ui_font(12),
        )
        horizon_menu.set("Next 14 Days")
        horizon_menu.pack(side="left", padx=(0, 12))

        status_lbl = ctk.CTkLabel(controls, text="", font=ui_font(12, bold=True))
        status_lbl.pack(side="left", padx=8)

        summary_frame = make_card(self.content, fg_color=BG_SURFACE, corner_radius=12)
        summary_frame.pack(fill="x", pady=(0, 10))

        plan_list = ctk.CTkScrollableFrame(
            self.content,
            fg_color="transparent",
            corner_radius=12,
        )
        plan_list.pack(fill="both", expand=True)

        def parse_horizon() -> int | None:
            choice = horizon_menu.get()
            if "14" in choice:
                return 14
            if "30" in choice:
                return 30
            return None

        def run_generator() -> None:
            try:
                cap_val = float(cap_entry.get().strip())
                if cap_val < 0.5 or cap_val > 16:
                    raise ValueError
            except ValueError:
                status_lbl.configure(
                    text="Enter capacity between 0.5 and 16 hrs/day.",
                    text_color=DANGER_TEXT,
                )
                return

            self.db.update_user_preferences(self.user_id, daily_capacity=cap_val)
            items = self.db.get_items(self.user_id)
            result = generate_study_plan(
                items,
                start_date=date.today(),
                daily_capacity=cap_val,
                horizon_days=parse_horizon(),
            )
            self.db.save_study_plan(self.user_id, result["sessions"])
            status_lbl.configure(text="Study plan updated.", text_color=SUCCESS_TEXT)
            render_plan(result, cap_val)

        action_btn(
            controls,
            "Generate Study Plan",
            command=run_generator,
            variant="primary",
            width=165,
        ).pack(side="right", padx=14, pady=14)

        def toggle_session(sid: int, var: ctk.BooleanVar) -> None:
            self.db.toggle_study_session(self.user_id, sid, var.get())

        def render_plan(plan_result: dict, cap_val: float) -> None:
            for w in summary_frame.winfo_children():
                w.destroy()
            for w in plan_list.winfo_children():
                w.destroy()

            saved_sessions = self.db.get_saved_study_sessions(self.user_id)
            req = plan_result["total_required"]
            sched = plan_result["total_scheduled"]
            deficits = plan_result["deficits"]

            hdr_txt = (
                f"Scheduled: {format_hours(sched)} of {format_hours(req)} "
                f"upcoming effort  •  Daily Limit: {format_hours(cap_val)}/day"
            )
            ctk.CTkLabel(
                summary_frame,
                text=hdr_txt,
                font=ui_font(14, bold=True),
                text_color=TEXT_PRIMARY,
            ).pack(anchor="w", padx=16, pady=(11, 4 if deficits else 11))

            if deficits:
                deficit_lines = ", ".join(
                    f"{d['item']['course']} – {d['item']['title']} "
                    f"({format_hours(d['unscheduled_hours'])} short)"
                    for d in deficits
                )
                ctk.CTkLabel(
                    summary_frame,
                    text=(
                        f"! Capacity Deficit: Not enough daily hours before "
                        f"deadline for: {deficit_lines}."
                    ),
                    text_color=DANGER_TEXT,
                    font=ui_font(12),
                    wraplength=880,
                    justify="left",
                ).pack(anchor="w", padx=16, pady=(0, 11))

            if not saved_sessions:
                empty = make_card(plan_list, fg_color=BG_SURFACE, corner_radius=12)
                empty.pack(fill="x", pady=6)
                ctk.CTkLabel(
                    empty,
                    text="No upcoming uncompleted deadlines in this horizon.",
                    text_color=TEXT_SECONDARY,
                    font=ui_font(13),
                ).pack(pady=35)
                return

            grouped: dict[str, list[dict]] = {}
            for s in saved_sessions:
                grouped.setdefault(s["study_date"], []).append(s)

            for day_iso, day_sessions in grouped.items():
                day_obj = date.fromisoformat(day_iso)
                day_total = round(sum(s["hours"] for s in day_sessions), 2)

                day_card = make_card(
                    plan_list,
                    fg_color=BG_SURFACE,
                    corner_radius=12,
                )
                day_card.pack(fill="x", pady=5)

                hdr = ctk.CTkFrame(day_card, fg_color="transparent")
                hdr.pack(fill="x", padx=14, pady=(10, 6))
                tag = " (Today)" if day_obj == date.today() else ""
                ctk.CTkLabel(
                    hdr,
                    text=f"{day_obj.strftime('%A, %b %d, %Y')}{tag}",
                    font=ui_font(15, bold=True),
                    text_color=TEXT_PRIMARY,
                ).pack(side="left")
                make_badge(
                    hdr,
                    f"{format_hours(day_total)} / {format_hours(cap_val)}",
                    SUCCESS_BTN if day_total <= cap_val else WARNING_BTN,
                    "#FFFFFF",
                    size=11,
                ).pack(side="right")

                for s in day_sessions:
                    s_row = make_card(
                        day_card,
                        fg_color=BG_ELEVATED,
                        corner_radius=9,
                    )
                    s_row.pack(fill="x", padx=14, pady=3)

                    done_var = ctk.BooleanVar(value=bool(s["completed"]))
                    ctk.CTkCheckBox(
                        s_row,
                        text="",
                        width=24,
                        corner_radius=6,
                        fg_color=ACCENT,
                        hover_color=ACCENT_HOVER,
                        variable=done_var,
                        command=lambda sid=s["id"], v=done_var: toggle_session(sid, v),
                    ).pack(side="left", padx=(12, 4), pady=9)

                    is_exam = s["item_type"] == "Exam"
                    make_badge(
                        s_row,
                        "EXAM REVISION" if is_exam else "STUDY BLOCK",
                        BADGE_EXAM if is_exam else BADGE_ASSIGN,
                    ).pack(side="left", padx=6)

                    ctk.CTkLabel(
                        s_row,
                        text=f"{s['course']}: {s['title']}",
                        font=ui_font(13, bold=True),
                        text_color=TEXT_PRIMARY,
                    ).pack(side="left", padx=8)

                    ctk.CTkLabel(
                        s_row,
                        text=f"{format_hours(s['hours'])}  •  Due {s['due_date']}",
                        text_color=TEXT_SECONDARY,
                        font=ui_font(12),
                    ).pack(side="right", padx=14)

                ctk.CTkFrame(day_card, height=8, fg_color="transparent").pack()

        initial_result = generate_study_plan(
            self.db.get_items(self.user_id),
            start_date=date.today(),
            daily_capacity=saved_cap,
            horizon_days=14,
        )
        self.db.save_study_plan(self.user_id, initial_result["sessions"])
        render_plan(initial_result, saved_cap)

    def show_reminders(self) -> None:
        self.clear_content()
        header = self._page_header(
            "Reminders & Clash Alerts",
            "Track overdue, today, upcoming deadlines, and custom revision notes",
        )

        _, current_lead = self.db.get_user_preferences(self.user_id)
        pref_box = ctk.CTkFrame(header, fg_color="transparent")
        pref_box.pack(side="right", anchor="center")
        ctk.CTkLabel(
            pref_box,
            text="Remind me before deadline:",
            text_color=TEXT_SECONDARY,
            font=ui_font(12),
        ).pack(side="left", padx=(0, 8))
        lead_options = ["1 day", "2 days", "3 days", "5 days", "7 days", "14 days"]
        lead_menu = ctk.CTkOptionMenu(
            pref_box,
            values=lead_options,
            width=112,
            height=34,
            corner_radius=9,
            fg_color=BG_SURFACE,
            button_color=NEUTRAL_BTN,
            button_hover_color=NEUTRAL_HOVER,
            font=ui_font(12),
        )
        suffix = "" if current_lead == 1 else "s"
        current_label = f"{current_lead} day{suffix}"
        lead_menu.set(current_label if current_label in lead_options else "3 days")
        lead_menu.pack(side="left")

        custom_form = make_card(self.content, fg_color=BG_SURFACE, corner_radius=12)
        custom_form.pack(fill="x", pady=(0, 12))
        r_title = styled_entry(
            custom_form,
            "Custom reminder (e.g. Revise Chapters 1-4)",
            width=370,
        )
        r_title.pack(side="left", padx=(14, 8), pady=14)

        r_date = styled_entry(custom_form, "YYYY-MM-DD", width=128)
        r_date.insert(0, date.today().isoformat())
        r_date.pack(side="left", padx=6, pady=14)

        r_note = styled_entry(custom_form, "Note (optional)", width=185)
        r_note.pack(side="left", padx=6, pady=14)

        r_msg = ctk.CTkLabel(self.content, text="", font=ui_font(12, bold=True))

        feed = ctk.CTkScrollableFrame(
            self.content,
            fg_color="transparent",
            corner_radius=12,
        )
        feed.pack(fill="both", expand=True)

        def show_r_msg(txt: str, color: str) -> None:
            r_msg.configure(text=txt, text_color=color)
            r_msg.pack(anchor="w", pady=(0, 6), before=feed)

        def on_lead_change(val: str) -> None:
            days_num = int(val.split()[0])
            self.db.update_user_preferences(self.user_id, reminder_days=days_num)
            self.refresh_sidebar_badges()
            self.render_top_alert_strip()
            render_feed()

        lead_menu.configure(command=on_lead_change)

        def add_reminder() -> None:
            title_val = r_title.get().strip()
            date_val = r_date.get().strip()
            if not title_val:
                show_r_msg("Enter a reminder title.", DANGER_TEXT)
                return
            try:
                parsed_d = datetime.strptime(date_val, "%Y-%m-%d").date().isoformat()
            except ValueError:
                show_r_msg("Use YYYY-MM-DD date format.", DANGER_TEXT)
                return
            self.db.add_custom_reminder(
                self.user_id,
                title_val,
                parsed_d,
                r_note.get(),
            )
            r_title.delete(0, "end")
            r_note.delete(0, "end")
            show_r_msg("Custom reminder added.", SUCCESS_TEXT)
            self.refresh_sidebar_badges()
            render_feed()

        action_btn(
            custom_form,
            "Add Reminder",
            command=add_reminder,
            variant="primary",
            width=124,
        ).pack(side="right", padx=14, pady=14)

        def complete_deadline(item_id: int) -> None:
            self.db.toggle_item_completed(self.user_id, item_id, True)
            self.refresh_sidebar_badges()
            self.render_top_alert_strip()
            render_feed()

        def dismiss_alert(item_id: int, kind: str) -> None:
            self.db.dismiss_auto_alert(self.user_id, item_id, kind)
            self.refresh_sidebar_badges()
            self.render_top_alert_strip()
            render_feed()

        def dismiss_custom(rid: int) -> None:
            self.db.dismiss_custom_reminder(self.user_id, rid)
            self.refresh_sidebar_badges()
            render_feed()

        def render_alert_row(
            parent,
            item: dict,
            tag: str,
            tag_color: str,
            alert_kind: str,
        ) -> None:
            row = make_card(parent, fg_color=BG_SURFACE, corner_radius=11)
            row.pack(fill="x", pady=4, padx=2)
            make_badge(row, tag, tag_color).pack(side="left", padx=(14, 10), pady=12)

            ctk.CTkLabel(
                row,
                text=f"[{item['item_type']}] {item['course']} — {item['title']}",
                font=ui_font(14, bold=True),
                text_color=TEXT_PRIMARY,
            ).pack(side="left", padx=4)

            action_btn(
                row,
                "Dismiss",
                command=lambda iid=item["id"], k=alert_kind: dismiss_alert(iid, k),
                variant="secondary",
                width=74,
                height=28,
            ).pack(side="right", padx=(4, 14))

            action_btn(
                row,
                "Mark Done",
                command=lambda iid=item["id"]: complete_deadline(iid),
                variant="success",
                width=92,
                height=28,
            ).pack(side="right", padx=4)

            eff = item["effort"] or format_hours(item["effort_hours"])
            ctk.CTkLabel(
                row,
                text=f"Due {item['due_date']}  •  Effort: {eff}",
                text_color=TEXT_SECONDARY,
                font=ui_font(12),
            ).pack(side="right", padx=12)

        def render_feed() -> None:
            for w in feed.winfo_children():
                w.destroy()

            data = self.db.get_active_reminders(self.user_id)
            clashes = detect_clashes(self.db.get_items(self.user_id))
            has_any = False

            if clashes:
                has_any = True
                ctk.CTkLabel(
                    feed,
                    text=f"! Schedule Clashes ({len(clashes)})",
                    text_color=DANGER_TEXT,
                    font=ui_font(15, bold=True),
                ).pack(anchor="w", padx=4, pady=(4, 6))
                for c in clashes:
                    c_row = make_card(
                        feed,
                        fg_color=DANGER_BG,
                        border_color=DANGER_BORDER,
                        corner_radius=11,
                    )
                    c_row.pack(fill="x", pady=4, padx=2)
                    ctk.CTkLabel(
                        c_row,
                        text=c.message,
                        text_color="#FBE9E7",
                        font=ui_font(13),
                        wraplength=760,
                        justify="left",
                    ).pack(side="left", padx=14, pady=12)
                    action_btn(
                        c_row,
                        "Open Week",
                        command=lambda d=c.start_date: self.jump_to_date(d),
                        variant="danger",
                        width=98,
                        height=30,
                    ).pack(side="right", padx=14, pady=10)

            if data["overdue"] or data["due_today"]:
                has_any = True
                ctk.CTkLabel(
                    feed,
                    text="Urgent: Overdue & Due Today",
                    text_color=WARNING_TEXT,
                    font=ui_font(15, bold=True),
                ).pack(anchor="w", padx=4, pady=(12, 6))
                for item in data["overdue"]:
                    days_late = abs(item["days_left"])
                    render_alert_row(
                        feed,
                        item,
                        f"OVERDUE ({days_late}d)",
                        BADGE_EXAM,
                        "overdue",
                    )
                for item in data["due_today"]:
                    render_alert_row(feed, item, "DUE TODAY", WARNING_BTN, "today")

            if data["upcoming"]:
                has_any = True
                lead_d = data["reminder_days"]
                ctk.CTkLabel(
                    feed,
                    text=f"Upcoming Within {lead_d} Day(s)",
                    font=ui_font(15, bold=True),
                    text_color=TEXT_PRIMARY,
                ).pack(anchor="w", padx=4, pady=(12, 6))
                for item in data["upcoming"]:
                    d_left = item["days_left"]
                    lbl = "TOMORROW" if d_left == 1 else f"IN {d_left} DAYS"
                    render_alert_row(feed, item, lbl, BADGE_ASSIGN, "upcoming")

            if data["custom"]:
                has_any = True
                ctk.CTkLabel(
                    feed,
                    text="Custom Study & Revision Reminders",
                    font=ui_font(15, bold=True),
                    text_color=TEXT_PRIMARY,
                ).pack(anchor="w", padx=4, pady=(12, 6))
                for r in data["custom"]:
                    r_row = make_card(feed, fg_color=BG_SURFACE, corner_radius=11)
                    r_row.pack(fill="x", pady=4, padx=2)
                    r_day = date.fromisoformat(r["remind_date"])
                    is_due = r_day <= date.today()
                    make_badge(
                        r_row,
                        "ACTIVE" if is_due else "REMINDER",
                        SUCCESS_BTN if is_due else NEUTRAL_BTN,
                    ).pack(side="left", padx=(14, 10), pady=12)

                    note_suffix = f"  —  {r['note']}" if r["note"] else ""
                    ctk.CTkLabel(
                        r_row,
                        text=f"{r['title']}{note_suffix}",
                        font=ui_font(14, bold=True),
                        text_color=TEXT_PRIMARY,
                    ).pack(side="left", padx=4)

                    action_btn(
                        r_row,
                        "Done",
                        command=lambda rid=r["id"]: dismiss_custom(rid),
                        variant="success",
                        width=72,
                        height=28,
                    ).pack(side="right", padx=(4, 14))

                    ctk.CTkLabel(
                        r_row,
                        text=f"Date: {r['remind_date']}",
                        text_color=TEXT_SECONDARY,
                        font=ui_font(12),
                    ).pack(side="right", padx=12)

            if not has_any:
                empty = make_card(feed, fg_color=BG_SURFACE, corner_radius=12)
                empty.pack(fill="x", pady=6)
                ctk.CTkLabel(
                    empty,
                    text="You're all caught up! No clashes or pending reminders.",
                    text_color=TEXT_SECONDARY,
                    font=ui_font(13),
                ).pack(pady=36)

        render_feed()


class AcademicPlannerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("green")
        self.title("Academic Planner — Deadline & Exam Planner")
        self.geometry("1260x790")
        self.minsize(1000, 650)
        self.configure(fg_color=BG_APP)
        self.db = Database()
        self.show_auth()

    def show_auth(self) -> None:
        for widget in self.winfo_children():
            widget.destroy()
        frame = AuthFrame(self, self.show_planner)
        frame.pack(fill="both", expand=True)

    def show_planner(self, user: tuple[int, str]) -> None:
        for widget in self.winfo_children():
            widget.destroy()
        frame = PlannerFrame(self, user)
        frame.pack(fill="both", expand=True)


if __name__ == "__main__":
    app = AcademicPlannerApp()
    app.mainloop()
