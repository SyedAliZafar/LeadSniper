"""
SMB Lead Finder - Local Business Discovery Tool for SEO & Web Agencies
Powered by Google Places API | Built for agency outreach & lead generation
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import csv
import json
import webbrowser
import os
import time
from datetime import datetime
from api import GooglePlacesAPI, CATEGORIES

# ─────────────────────────────────────────────
#  COLOUR PALETTE & STYLES
# ─────────────────────────────────────────────
BG_DARK    = "#0f1623"
BG_PANEL   = "#161e2e"
BG_CARD    = "#1c2640"
BG_ROW_ALT = "#1a2235"
ACCENT     = "#3b82f6"
ACCENT2    = "#f59e0b"
HOT_RED    = "#ef4444"
WARM_ORG   = "#f97316"
OK_GREEN   = "#22c55e"
TEXT_PRI   = "#f1f5f9"
TEXT_SEC   = "#94a3b8"
TEXT_DIM   = "#475569"
BORDER     = "#1e293b"

FONT_TITLE  = ("Georgia", 22, "bold")
FONT_SUB    = ("Georgia", 13)
FONT_LABEL  = ("Helvetica", 10, "bold")
FONT_BODY   = ("Helvetica", 10)
FONT_SMALL  = ("Helvetica", 9)
FONT_MONO   = ("Courier", 9)

# ─────────────────────────────────────────────
#  HELPER: rounded-look frame (ttk)
# ─────────────────────────────────────────────
def make_style():
    s = ttk.Style()
    s.theme_use("clam")
    s.configure("Dark.TFrame",      background=BG_DARK)
    s.configure("Panel.TFrame",     background=BG_PANEL)
    s.configure("Card.TFrame",      background=BG_CARD)
    s.configure("Accent.TButton",   background=ACCENT,   foreground=TEXT_PRI, font=FONT_LABEL, padding=(14, 8))
    s.configure("Green.TButton",    background=OK_GREEN, foreground=BG_DARK,  font=FONT_LABEL, padding=(12, 7))
    s.configure("Ghost.TButton",    background=BG_CARD,  foreground=TEXT_SEC, font=FONT_SMALL, padding=(10, 6))
    s.configure("Treeview",         background=BG_CARD,  fieldbackground=BG_CARD,
                foreground=TEXT_PRI, rowheight=28, font=FONT_BODY)
    s.configure("Treeview.Heading", background=BG_PANEL, foreground=TEXT_SEC,
                font=FONT_LABEL, relief="flat")
    s.map("Treeview",               background=[("selected", ACCENT)])
    s.configure("TEntry",           fieldbackground=BG_CARD, foreground=TEXT_PRI,
                insertcolor=TEXT_PRI, font=FONT_BODY)
    s.configure("TCombobox",        fieldbackground=BG_CARD, foreground=TEXT_PRI,
                selectbackground=ACCENT, font=FONT_BODY)
    s.configure("Horizontal.TProgressbar", troughcolor=BG_CARD, background=ACCENT)
    return s


# ─────────────────────────────────────────────
#  TOOLTIP
# ─────────────────────────────────────────────
class ToolTip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text   = text
        self.tip    = None
        widget.bind("<Enter>", self.show)
        widget.bind("<Leave>", self.hide)

    def show(self, _=None):
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry(f"+{x}+{y}")
        tk.Label(self.tip, text=self.text, background="#1e293b", foreground=TEXT_SEC,
                 font=FONT_SMALL, relief="flat", padx=8, pady=4).pack()

    def hide(self, _=None):
        if self.tip:
            self.tip.destroy()
            self.tip = None


# ─────────────────────────────────────────────
#  LEAD DETAIL POPUP
# ─────────────────────────────────────────────
class LeadDetailWindow(tk.Toplevel):
    def __init__(self, parent, lead: dict):
        super().__init__(parent)
        self.title(lead.get("name", "Business Details"))
        self.configure(bg=BG_DARK)
        self.resizable(False, False)
        self.geometry("520x460")
        self._build(lead)

    def _build(self, lead):
        # Header
        hdr = tk.Frame(self, bg=ACCENT, pady=16)
        hdr.pack(fill="x")
        tk.Label(hdr, text=lead.get("name", ""), font=("Georgia", 16, "bold"),
                 bg=ACCENT, fg="white").pack()
        tk.Label(hdr, text=f"{lead.get('category','')}  ·  {lead.get('city','')}",
                 font=FONT_SMALL, bg=ACCENT, fg="#dbeafe").pack()

        body = tk.Frame(self, bg=BG_DARK, padx=24, pady=18)
        body.pack(fill="both", expand=True)

        fields = [
            ("📍 Address",  lead.get("address", "—")),
            ("📞 Phone",    lead.get("phone", "—")),
            ("✉️  Email",   lead.get("email", "—")),
            ("🌐 Website",  lead.get("website", "No website")),
            ("⭐ Rating",   f"{lead.get('rating', '—')}  ({lead.get('reviews', 0)} reviews)"),
            ("🏢 Place ID", lead.get("place_id", "—")),
            ("📅 Found",    lead.get("found_at", "—")),
        ]

        for label, value in fields:
            row = tk.Frame(body, bg=BG_DARK)
            row.pack(fill="x", pady=4)
            tk.Label(row, text=label, font=FONT_LABEL, bg=BG_DARK,
                     fg=TEXT_SEC, width=14, anchor="w").pack(side="left")
            color = HOT_RED if value == "No website" else TEXT_PRI
            val_lbl = tk.Label(row, text=value, font=FONT_BODY, bg=BG_DARK,
                               fg=color, anchor="w", wraplength=340, justify="left")
            val_lbl.pack(side="left", fill="x", expand=True)
            # Copy button for actionable fields
            if value and value not in ("—", "No website"):
                btn = tk.Button(row, text="⧉", font=FONT_SMALL, bg=BG_CARD,
                                fg=TEXT_DIM, relief="flat", bd=0, padx=4,
                                command=lambda v=value: self._copy(v))
                btn.pack(side="right", padx=(4, 0))

        # Open in Maps
        sep = tk.Frame(body, bg=BORDER, height=1)
        sep.pack(fill="x", pady=10)

        btn_row = tk.Frame(body, bg=BG_DARK)
        btn_row.pack()
        maps_url = f"https://www.google.com/maps/place/?q=place_id:{lead.get('place_id','')}"
        tk.Button(btn_row, text="🗺  Open in Google Maps", font=FONT_LABEL,
                  bg=ACCENT, fg="white", relief="flat", padx=12, pady=7,
                  command=lambda: webbrowser.open(maps_url)).pack(side="left", padx=4)
        tk.Button(btn_row, text="✕  Close", font=FONT_LABEL,
                  bg=BG_CARD, fg=TEXT_SEC, relief="flat", padx=12, pady=7,
                  command=self.destroy).pack(side="left", padx=4)

    def _copy(self, text):
        self.clipboard_clear()
        self.clipboard_append(text)


# ─────────────────────────────────────────────
#  MAIN APPLICATION WINDOW
# ─────────────────────────────────────────────
class SMBLeadFinder(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("SMB Lead Finder — Agency Edition")
        self.geometry("1280x800")
        self.minsize(900, 600)
        self.configure(bg=BG_DARK)
        make_style()

        self.api_key    = tk.StringVar()
        self.city_var   = tk.StringVar(value="Berlin")
        self.custom_city= tk.StringVar()
        self.cat_var    = tk.StringVar(value=list(CATEGORIES.keys())[0])
        self.radius_var = tk.StringVar(value="5000")
        self.status_var = tk.StringVar(value="Ready — enter your Google Places API key to begin.")

        self.leads_data    = []   # all fetched leads
        self.pipeline_data = []   # manually added to pipeline
        self._search_thread = None

        self._build_ui()

    # ── LAYOUT ────────────────────────────────
    def _build_ui(self):
        self._build_header()
        main = tk.PanedWindow(self, orient="horizontal", bg=BG_DARK, sashwidth=4,
                               sashrelief="flat", sashpad=2)
        main.pack(fill="both", expand=True, padx=0, pady=0)

        sidebar = self._build_sidebar(main)
        results = self._build_results(main)

        main.add(sidebar, minsize=280)
        main.add(results, minsize=500)
        main.sash_place(0, 310, 0)

        self._build_statusbar()

    def _build_header(self):
        hdr = tk.Frame(self, bg=BG_PANEL, pady=0)
        hdr.pack(fill="x")

        inner = tk.Frame(hdr, bg=BG_PANEL, padx=20, pady=14)
        inner.pack(fill="x")

        # Logo + title
        left = tk.Frame(inner, bg=BG_PANEL)
        left.pack(side="left")
        tk.Label(left, text="🔍", font=("Helvetica", 24), bg=BG_PANEL, fg=ACCENT).pack(side="left", padx=(0,10))
        tk.Label(left, text="SMB Lead Finder", font=FONT_TITLE, bg=BG_PANEL, fg=TEXT_PRI).pack(side="left")
        tk.Label(left, text="  Agency Edition", font=FONT_SUB, bg=BG_PANEL, fg=TEXT_DIM).pack(side="left", pady=6)

        # API key entry
        right = tk.Frame(inner, bg=BG_PANEL)
        right.pack(side="right")
        tk.Label(right, text="Google Places API Key:", font=FONT_SMALL, bg=BG_PANEL, fg=TEXT_SEC).pack(side="left", padx=(0,6))
        key_entry = tk.Entry(right, textvariable=self.api_key, show="•", width=38,
                             bg=BG_CARD, fg=TEXT_PRI, insertbackground=TEXT_PRI,
                             relief="flat", font=FONT_MONO, bd=0)
        key_entry.pack(side="left", ipady=6, padx=(0,4))
        tk.Button(right, text="👁", bg=BG_CARD, fg=TEXT_DIM, relief="flat", bd=0,
                  command=lambda: key_entry.config(show="" if key_entry.cget("show") == "•" else "•")
                  ).pack(side="left")
        ToolTip(key_entry, "Get your free key at: console.cloud.google.com → Places API")

        # Divider
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")

    def _build_sidebar(self, parent):
        frame = tk.Frame(parent, bg=BG_PANEL)

        # ── City section
        sec = self._section(frame, "📍  Location")
        tk.Label(sec, text="Preset cities:", font=FONT_SMALL, bg=BG_PANEL, fg=TEXT_DIM).pack(anchor="w")

        cities = [
            "Berlin","Munich","Hamburg","Frankfurt","Cologne","Düsseldorf","Stuttgart",
            "London","Manchester","Birmingham","Leeds","Bristol","Glasgow",
            "Paris","Lyon","Marseille","Toulouse","Nice",
            "Madrid","Barcelona","Seville","Valencia",
            "Amsterdam","Rotterdam","Brussels","Vienna","Zurich","Geneva",
            "New York","Los Angeles","Chicago","Houston","Miami","Seattle",
            "Toronto","Vancouver","Montreal",
            "Sydney","Melbourne","Brisbane",
            "Singapore","Dubai","Tokyo","Cape Town","Nairobi",
        ]
        city_cb = ttk.Combobox(sec, textvariable=self.city_var, values=cities,
                               state="readonly", font=FONT_BODY)
        city_cb.pack(fill="x", pady=(4, 8))

        tk.Label(sec, text="Or enter a custom city:", font=FONT_SMALL, bg=BG_PANEL, fg=TEXT_DIM).pack(anchor="w")
        tk.Entry(sec, textvariable=self.custom_city, bg=BG_CARD, fg=TEXT_PRI,
                 insertbackground=TEXT_PRI, relief="flat", font=FONT_BODY).pack(fill="x", ipady=5, pady=(4,0))
        tk.Label(sec, text="(Custom city overrides preset above)", font=FONT_SMALL,
                 bg=BG_PANEL, fg=TEXT_DIM).pack(anchor="w", pady=(2,0))

        # ── Category section
        sec2 = self._section(frame, "📂  Business Category")
        cat_labels = [f"{v['icon']}  {v['label']}" for v in CATEGORIES.values()]
        cat_keys   = list(CATEGORIES.keys())
        cat_cb = ttk.Combobox(sec2, values=cat_labels, state="readonly", font=FONT_BODY)
        cat_cb.current(0)
        cat_cb.pack(fill="x", pady=4)
        cat_cb.bind("<<ComboboxSelected>>",
                    lambda e: self.cat_var.set(cat_keys[cat_cb.current()]))

        # ── Radius / Results
        sec3 = self._section(frame, "⚙️  Search Settings")
        tk.Label(sec3, text="Search radius (metres):", font=FONT_SMALL, bg=BG_PANEL, fg=TEXT_DIM).pack(anchor="w")
        radius_cb = ttk.Combobox(sec3, textvariable=self.radius_var,
                                 values=["1000","2000","5000","10000","20000","50000"],
                                 state="readonly", font=FONT_BODY)
        radius_cb.pack(fill="x", pady=4)

        # ── Search button
        self.search_btn = tk.Button(frame, text="🔍  Find Local Businesses",
                                    font=FONT_LABEL, bg=ACCENT, fg="white",
                                    relief="flat", padx=0, pady=12,
                                    command=self._start_search)
        self.search_btn.pack(fill="x", padx=16, pady=(10, 4))

        self.stop_btn = tk.Button(frame, text="⏹  Stop",
                                  font=FONT_LABEL, bg=BG_CARD, fg=HOT_RED,
                                  relief="flat", padx=0, pady=9,
                                  command=self._stop_search, state="disabled")
        self.stop_btn.pack(fill="x", padx=16, pady=(0,8))

        # ── Progress bar
        self.progress = ttk.Progressbar(frame, mode="indeterminate",
                                         style="Horizontal.TProgressbar", length=200)
        self.progress.pack(fill="x", padx=16, pady=(0, 10))

        # ── Pipeline actions
        sec4 = self._section(frame, "📋  Pipeline Actions")
        self.pipeline_count_lbl = tk.Label(sec4, text="0 leads in pipeline",
                                            font=FONT_BODY, bg=BG_PANEL, fg=TEXT_SEC)
        self.pipeline_count_lbl.pack(anchor="w", pady=(0, 8))

        tk.Button(sec4, text="➕  Add Selected to Pipeline",
                  font=FONT_SMALL, bg=OK_GREEN, fg=BG_DARK,
                  relief="flat", padx=8, pady=7,
                  command=self._add_to_pipeline).pack(fill="x", pady=2)

        tk.Button(sec4, text="📄  Export Pipeline → CSV",
                  font=FONT_SMALL, bg=BG_CARD, fg=TEXT_PRI,
                  relief="flat", padx=8, pady=7,
                  command=self._export_csv).pack(fill="x", pady=2)

        tk.Button(sec4, text="🔥  Export Hot Leads (No Website)",
                  font=FONT_SMALL, bg=HOT_RED, fg="white",
                  relief="flat", padx=8, pady=7,
                  command=self._export_hot).pack(fill="x", pady=2)

        tk.Button(sec4, text="🗑  Clear Pipeline",
                  font=FONT_SMALL, bg=BG_CARD, fg=TEXT_DIM,
                  relief="flat", padx=8, pady=7,
                  command=self._clear_pipeline).pack(fill="x", pady=2)

        tk.Button(sec4, text="📋  View Pipeline",
                  font=FONT_SMALL, bg=ACCENT2, fg=BG_DARK,
                  relief="flat", padx=8, pady=7,
                  command=self._show_pipeline_tab).pack(fill="x", pady=2)

        return frame

    def _build_results(self, parent):
        frame = tk.Frame(parent, bg=BG_DARK)

        # Tab bar
        tab_row = tk.Frame(frame, bg=BG_PANEL, pady=0)
        tab_row.pack(fill="x")
        tk.Frame(frame, bg=BORDER, height=1).pack(fill="x")

        self.tabs = ttk.Notebook(frame)
        self.tabs.pack(fill="both", expand=True)

        # ── Tab 1: Search Results
        self.results_frame = tk.Frame(self.tabs, bg=BG_DARK)
        self.tabs.add(self.results_frame, text="  🔎  Search Results  ")
        self._build_results_tab(self.results_frame)

        # ── Tab 2: Pipeline
        self.pipeline_frame = tk.Frame(self.tabs, bg=BG_DARK)
        self.tabs.add(self.pipeline_frame, text="  📋  Pipeline  ")
        self._build_pipeline_tab(self.pipeline_frame)

        return frame

    def _build_results_tab(self, parent):
        # Toolbar
        toolbar = tk.Frame(parent, bg=BG_PANEL, pady=8, padx=12)
        toolbar.pack(fill="x")

        self.result_count_lbl = tk.Label(toolbar, text="No results yet", font=FONT_SMALL,
                                          bg=BG_PANEL, fg=TEXT_DIM)
        self.result_count_lbl.pack(side="left")

        tk.Button(toolbar, text="Select All", font=FONT_SMALL, bg=BG_CARD,
                  fg=TEXT_SEC, relief="flat", padx=8, pady=4,
                  command=self._select_all).pack(side="right", padx=2)
        tk.Button(toolbar, text="Deselect All", font=FONT_SMALL, bg=BG_CARD,
                  fg=TEXT_SEC, relief="flat", padx=8, pady=4,
                  command=self._deselect_all).pack(side="right", padx=2)
        tk.Button(toolbar, text="🔥 Select No-Website Only", font=FONT_SMALL, bg=HOT_RED,
                  fg="white", relief="flat", padx=8, pady=4,
                  command=self._select_no_website).pack(side="right", padx=6)

        tk.Frame(parent, bg=BORDER, height=1).pack(fill="x")

        # Treeview
        cols = ("select", "name", "phone", "email", "website", "rating", "reviews", "address")
        self.tree = ttk.Treeview(parent, columns=cols, show="headings",
                                  selectmode="extended")

        col_cfg = [
            ("select",  "✓",        42,  "center"),
            ("name",    "Business", 220, "w"),
            ("phone",   "Phone",    140, "center"),
            ("email",   "Email",    200, "w"),
            ("website", "Website",  200, "w"),
            ("rating",  "⭐ Rating", 70,  "center"),
            ("reviews", "Reviews",  70,  "center"),
            ("address", "Address",  260, "w"),
        ]
        for cid, head, width, anchor in col_cfg:
            self.tree.heading(cid, text=head, command=lambda c=cid: self._sort_col(c))
            self.tree.column(cid, width=width, anchor=anchor, minwidth=40)

        # Scrollbars
        vsb = ttk.Scrollbar(parent, orient="vertical",   command=self.tree.yview)
        hsb = ttk.Scrollbar(parent, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.pack(side="top",    fill="both", expand=True)
        hsb.pack(side="bottom", fill="x")
        vsb.pack(side="right",  fill="y")

        self.tree.tag_configure("no_website", foreground=HOT_RED)
        self.tree.tag_configure("has_website", foreground=TEXT_PRI)
        self.tree.tag_configure("alt",         background=BG_ROW_ALT)

        self.tree.bind("<Double-1>", self._on_row_double_click)
        self.tree.bind("<space>",    self._on_space_toggle)

    def _build_pipeline_tab(self, parent):
        toolbar = tk.Frame(parent, bg=BG_PANEL, pady=8, padx=12)
        toolbar.pack(fill="x")
        self.pipeline_count_tab = tk.Label(toolbar, text="Pipeline is empty", font=FONT_SMALL,
                                            bg=BG_PANEL, fg=TEXT_DIM)
        self.pipeline_count_tab.pack(side="left")

        tk.Frame(parent, bg=BORDER, height=1).pack(fill="x")

        cols = ("name", "city", "category", "phone", "email", "website", "rating", "added")
        self.pipeline_tree = ttk.Treeview(parent, columns=cols, show="headings",
                                           selectmode="extended")
        pcol_cfg = [
            ("name",     "Business",  200, "w"),
            ("city",     "City",       100, "center"),
            ("category", "Category",   140, "w"),
            ("phone",    "Phone",      140, "center"),
            ("email",    "Email",      200, "w"),
            ("website",  "Website",    180, "w"),
            ("rating",   "⭐",          60, "center"),
            ("added",    "Added",      130, "center"),
        ]
        for cid, head, width, anchor in pcol_cfg:
            self.pipeline_tree.heading(cid, text=head)
            self.pipeline_tree.column(cid, width=width, anchor=anchor, minwidth=40)

        pvsb = ttk.Scrollbar(parent, orient="vertical",   command=self.pipeline_tree.yview)
        phsb = ttk.Scrollbar(parent, orient="horizontal", command=self.pipeline_tree.xview)
        self.pipeline_tree.configure(yscrollcommand=pvsb.set, xscrollcommand=phsb.set)

        self.pipeline_tree.pack(side="top",    fill="both", expand=True)
        phsb.pack(side="bottom", fill="x")
        pvsb.pack(side="right",  fill="y")

        self.pipeline_tree.tag_configure("no_website", foreground=HOT_RED)
        self.pipeline_tree.bind("<Double-1>", self._on_pipeline_double_click)

    def _build_statusbar(self):
        bar = tk.Frame(self, bg=BG_PANEL, pady=5)
        bar.pack(fill="x", side="bottom")
        tk.Frame(bar, bg=BORDER, height=1).pack(fill="x")
        inner = tk.Frame(bar, bg=BG_PANEL, padx=16)
        inner.pack(fill="x")
        tk.Label(inner, textvariable=self.status_var, font=FONT_SMALL,
                 bg=BG_PANEL, fg=TEXT_DIM, anchor="w").pack(side="left")
        tk.Label(inner, text="Made for SEO & Web Agencies", font=FONT_SMALL,
                 bg=BG_PANEL, fg=TEXT_DIM).pack(side="right")

    def _section(self, parent, title):
        """Titled section block for sidebar."""
        outer = tk.Frame(parent, bg=BG_PANEL)
        outer.pack(fill="x", padx=14, pady=(14, 0))
        tk.Label(outer, text=title, font=FONT_LABEL, bg=BG_PANEL, fg=ACCENT).pack(anchor="w")
        tk.Frame(outer, bg=BORDER, height=1).pack(fill="x", pady=(3, 8))
        return outer

    # ── SEARCH ────────────────────────────────
    def _start_search(self):
        key = self.api_key.get().strip()
        if not key:
            messagebox.showwarning("API Key Missing",
                "Please enter your Google Places API key in the header.\n\n"
                "Get a free key at: console.cloud.google.com → Places API")
            return

        city = self.custom_city.get().strip() or self.city_var.get()
        cat  = self.cat_var.get()

        self.leads_data.clear()
        self.tree.delete(*self.tree.get_children())
        self.result_count_lbl.config(text="Searching...")
        self.status_var.set(f"Searching for {CATEGORIES[cat]['label']} businesses in {city}…")
        self.search_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.progress.start(12)
        self._stop_flag = False

        api = GooglePlacesAPI(key)
        thread = threading.Thread(target=self._run_search, args=(api, city, cat), daemon=True)
        thread.start()

    def _run_search(self, api, city, category):
        try:
            results = api.search_businesses(
                city=city,
                category=category,
                radius=int(self.radius_var.get()),
                stop_flag=lambda: self._stop_flag,
                progress_cb=self._update_status,
            )
            self.leads_data = results
            self.after(0, self._populate_results, results, city, category)
        except Exception as e:
            self.after(0, self._search_error, str(e))

    def _populate_results(self, results, city, category):
        self.progress.stop()
        self.search_btn.config(state="normal")
        self.stop_btn.config(state="disabled")

        self.tree.delete(*self.tree.get_children())
        hot = 0
        for i, biz in enumerate(results):
            has_web = bool(biz.get("website"))
            tag = ("no_website",) if not has_web else ("has_website",)
            if i % 2 == 1:
                tag = tag + ("alt",)
            if not has_web:
                hot += 1

            self.tree.insert("", "end", iid=str(i), tags=tag, values=(
                "☐",
                biz.get("name", ""),
                biz.get("phone", "—"),
                biz.get("email", "—"),
                biz.get("website") or "⚠ No website",
                biz.get("rating", "—"),
                biz.get("reviews", "—"),
                biz.get("address", ""),
            ))

        n = len(results)
        self.result_count_lbl.config(
            text=f"{n} businesses found · 🔥 {hot} have no website (prime leads)")
        self.status_var.set(
            f"Done — {n} results for {CATEGORIES[category]['label']} in {city}. "
            f"Double-click a row for full details.")

    def _search_error(self, err):
        self.progress.stop()
        self.search_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.status_var.set(f"Error: {err}")
        messagebox.showerror("Search Error", f"Something went wrong:\n\n{err}")

    def _stop_search(self):
        self._stop_flag = True
        self.stop_btn.config(state="disabled")
        self.status_var.set("Search stopped by user.")
        self.progress.stop()

    def _update_status(self, msg):
        self.after(0, lambda: self.status_var.set(msg))

    # ── SELECTION ─────────────────────────────
    def _select_all(self):
        for iid in self.tree.get_children():
            self.tree.set(iid, "select", "☑")

    def _deselect_all(self):
        for iid in self.tree.get_children():
            self.tree.set(iid, "select", "☐")

    def _select_no_website(self):
        self._deselect_all()
        for iid in self.tree.get_children():
            val = self.tree.set(iid, "website")
            if "No website" in val:
                self.tree.set(iid, "select", "☑")

    def _on_space_toggle(self, event):
        for iid in self.tree.selection():
            cur = self.tree.set(iid, "select")
            self.tree.set(iid, "select", "☑" if cur == "☐" else "☐")

    def _on_row_double_click(self, event):
        iid = self.tree.identify_row(event.y)
        if not iid:
            return
        idx = int(iid)
        if idx < len(self.leads_data):
            LeadDetailWindow(self, self.leads_data[idx])

    def _on_pipeline_double_click(self, event):
        iid = self.pipeline_tree.identify_row(event.y)
        if not iid:
            return
        idx = int(iid)
        if idx < len(self.pipeline_data):
            LeadDetailWindow(self, self.pipeline_data[idx])

    def _sort_col(self, col):
        """Click column header to sort."""
        data = [(self.tree.set(k, col), k) for k in self.tree.get_children("")]
        data.sort(reverse=False)
        for idx, (_, k) in enumerate(data):
            self.tree.move(k, "", idx)

    # ── PIPELINE ──────────────────────────────
    def _add_to_pipeline(self):
        selected_iids = [iid for iid in self.tree.get_children()
                         if self.tree.set(iid, "select") == "☑"]
        if not selected_iids:
            messagebox.showinfo("Nothing Selected",
                "Tick the ☐ checkbox column (or press Space) on the rows you want, "
                "then click Add to Pipeline.")
            return

        added = 0
        existing_ids = {b.get("place_id") for b in self.pipeline_data}
        city = self.custom_city.get().strip() or self.city_var.get()
        cat  = self.cat_var.get()

        for iid in selected_iids:
            idx = int(iid)
            biz = dict(self.leads_data[idx])
            if biz.get("place_id") in existing_ids:
                continue
            biz["city"]     = city
            biz["category"] = CATEGORIES[cat]["label"]
            biz["found_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            self.pipeline_data.append(biz)
            existing_ids.add(biz.get("place_id"))
            added += 1

        self._refresh_pipeline_tree()
        self.status_var.set(f"✅ Added {added} leads to pipeline. Total: {len(self.pipeline_data)}")

    def _refresh_pipeline_tree(self):
        self.pipeline_tree.delete(*self.pipeline_tree.get_children())
        for i, biz in enumerate(self.pipeline_data):
            has_web = bool(biz.get("website"))
            tag = ("no_website",) if not has_web else ()
            self.pipeline_tree.insert("", "end", iid=str(i), tags=tag, values=(
                biz.get("name", ""),
                biz.get("city", ""),
                biz.get("category", ""),
                biz.get("phone", "—"),
                biz.get("email", "—"),
                biz.get("website") or "⚠ No website",
                biz.get("rating", "—"),
                biz.get("found_at", ""),
            ))
        n = len(self.pipeline_data)
        self.pipeline_count_lbl.config(text=f"{n} leads in pipeline")
        self.pipeline_count_tab.config(text=f"{n} leads  ·  🔥 {sum(1 for b in self.pipeline_data if not b.get('website'))} have no website")

    def _show_pipeline_tab(self):
        self.tabs.select(1)

    def _clear_pipeline(self):
        if not self.pipeline_data:
            return
        if messagebox.askyesno("Clear Pipeline", f"Remove all {len(self.pipeline_data)} leads from the pipeline?"):
            self.pipeline_data.clear()
            self._refresh_pipeline_tree()
            self.status_var.set("Pipeline cleared.")

    # ── EXPORT ────────────────────────────────
    def _export_csv(self, hot_only=False):
        data = [b for b in self.pipeline_data if not b.get("website")] if hot_only else self.pipeline_data
        if not data:
            messagebox.showinfo("Nothing to Export", "Your pipeline is empty. Add some leads first.")
            return

        suffix = "_hot_leads" if hot_only else "_all_leads"
        default = f"smb_leads_{datetime.now().strftime('%Y%m%d_%H%M')}{suffix}.csv"
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*")],
            initialfile=default,
            title="Save Lead Export"
        )
        if not path:
            return

        fields = ["name", "city", "category", "address", "phone", "email",
                  "website", "rating", "reviews", "place_id", "found_at"]
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(data)

        self.status_var.set(f"✅ Exported {len(data)} leads → {os.path.basename(path)}")
        if messagebox.askyesno("Export Complete", f"Saved {len(data)} leads.\n\nOpen the file now?"):
            webbrowser.open(f"file://{os.path.abspath(path)}")

    def _export_hot(self):
        self._export_csv(hot_only=True)


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────
if __name__ == "__main__":
    app = SMBLeadFinder()
    app.mainloop()
