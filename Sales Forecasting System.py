"""SalesPredict AI: Predict Tomorrow. Grow Today."""
import queue
import threading
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk
import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

import engine

BG, WHITE, GREEN, DARK = "#F7FAF8", "#FFFFFF", "#16A36A", "#087443"
LIGHT, TEXT, MUTED, BORDER = "#E5F7ED", "#172B22", "#718078", "#E1EBE5"
FIELDS = {"date": ["date"], "revenue": ["sales", "revenue", "amount", "total"],
          "quantity": ["quantity", "qty", "units"], "product": ["product name", "product", "item"],
          "category": ["category"], "region": ["region", "state", "country", "city"],
          "order": ["order id", "order_id", "invoice"]}


def table(parent, columns, rows, height=8):
    frame = ctk.CTkFrame(parent, fg_color=WHITE)
    tree = ttk.Treeview(frame, columns=list(range(len(columns))), show="headings", height=height)
    for i, name in enumerate(columns):
        tree.heading(i, text=name)
        tree.column(i, width=120, minwidth=90)
    for row in rows:
        tree.insert("", "end", values=list(row))
    bar = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
    tree.configure(xscrollcommand=bar.set)
    tree.pack(fill="x")
    bar.pack(fill="x")
    frame.pack(fill="x", padx=8, pady=8)


def chart(parent, title, draw):
    figure = Figure(figsize=(9, 3), dpi=100, facecolor=WHITE)
    axis = figure.add_subplot()
    draw(axis)
    axis.set_title(title, color=TEXT, loc="left", fontweight="bold")
    axis.spines[["top", "right"]].set_visible(False)
    axis.tick_params(colors=MUTED, labelsize=8)
    figure.tight_layout()
    canvas = FigureCanvasTkAgg(figure, parent)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="x", padx=8, pady=8)


def button(parent, text, command):
    return ctk.CTkButton(parent, text=text, command=command, fg_color=GREEN,
                         hover_color=DARK, corner_radius=10, height=36)


def export(frame):
    path = filedialog.asksaveasfilename(defaultextension=".xlsx",
                                        filetypes=[("Excel", "*.xlsx"), ("CSV", "*.csv")])
    if not path:
        return
    try:
        if path.lower().endswith(".csv"):
            frame.to_csv(path, index=False)
        else:
            frame.to_excel(path, index=False)
        messagebox.showinfo("Exported", f"Saved to {path}")
    except Exception as exc:
        messagebox.showerror("Export failed", str(exc))


class App(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=BG)
        self.title("SalesPredict")
        self.geometry("1200x760")
        self.minsize(980, 640)
        self.raw = self.df = self.result = None
        self.jobs = queue.Queue()
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Treeview", rowheight=28, background=WHITE, foreground=TEXT)
        style.configure("Treeview.Heading", background=LIGHT, foreground=DARK)

        side = ctk.CTkFrame(self, width=220, fg_color=WHITE, corner_radius=0)
        side.pack(side="left", fill="y")
        ctk.CTkLabel(side, text="ZaBir HaSan", text_color=DARK,
                     font=("Segoe UI", 22, "bold")).pack(padx=24, pady=(28, 0))
        ctk.CTkLabel(side, text="Predict Tomorrow. Grow Today.",
                     text_color=MUTED).pack(pady=(0, 24))
        self.pages = {"Dashboard": self.dashboard, "Dataset": self.dataset,
                      "Forecasting": self.forecasting,
                      "Products": lambda: self.ranking("product", "category"),
                      "Regions": lambda: self.ranking("region"), "History": self.history}
        self.nav = {}
        for name in self.pages:
            self.nav[name] = ctk.CTkButton(side, text=name, anchor="w", height=40,
                                           fg_color="transparent", text_color=TEXT,
                                           hover_color=LIGHT, command=lambda n=name: self.show(n))
            self.nav[name].pack(fill="x", padx=14, pady=3)
        self.status = ctk.CTkLabel(self, text="No dataset loaded", text_color=MUTED, anchor="w")
        self.status.pack(side="bottom", fill="x", padx=20)
        self.header = ctk.CTkLabel(self, font=("Segoe UI", 24, "bold"),
                                   text_color=TEXT, anchor="w")
        self.header.pack(fill="x", padx=24, pady=(18, 6))
        self.body = None
        self.show("Dashboard")
        self.after(100, self.poll)

    def show(self, name):
        self.current = name
        self.header.configure(text=name)
        for key, item in self.nav.items():
            item.configure(fg_color=LIGHT if key == name else "transparent")
        if self.body:
            self.body.destroy()
        self.body = ctk.CTkScrollableFrame(self, fg_color=BG)
        self.body.pack(fill="both", expand=True, padx=16, pady=8)
        if self.df is None and name not in ("Dataset", "History"):
            ctk.CTkLabel(self.body, text="Import a sales dataset to see this page.",
                         text_color=MUTED).pack(pady=60)
            button(self.body, "Import dataset", lambda: self.show("Dataset")).pack()
            return
        try:
            self.pages[name]()
        except Exception as exc:
            messagebox.showerror(name, str(exc))

    def dashboard(self):
        df = self.df
        monthly = engine.series(df, "revenue", "Monthly")
        orders = df["order"].nunique() if df["order"].notna().any() else None
        growth = (monthly.iloc[-1] / monthly.iloc[-2] - 1) * 100 \
            if len(monthly) > 1 and monthly.iloc[-2] else None
        total = df["revenue"].sum()
        cards = [
            ("Total revenue", f"{total:,.0f}"),
            ("Total orders", f"{orders:,}" if orders else "Not mapped"),
            ("Average order value", f"{total / orders:,.2f}" if orders else "Not mapped"),
            ("Units sold", f"{df['quantity'].sum():,.0f}" if df["quantity"].notna().any() else "Not mapped"),
            ("Products", f"{df['product'].nunique():,}" if df["product"].notna().any() else "Not mapped"),
            ("Latest month", f"{monthly.iloc[-1]:,.0f}" if len(monthly) else "No full month"),
            ("Monthly growth", f"{growth:+.1f}%" if growth is not None else "Unavailable"),
            ("Last forecast total", f"{self.result[1].sum():,.0f}" if self.result else "Not run yet"),
        ]
        grid = ctk.CTkFrame(self.body, fg_color="transparent")
        grid.pack(fill="x")
        grid.grid_columnconfigure((0, 1, 2, 3), weight=1)
        for i, (label, value) in enumerate(cards):
            card = ctk.CTkFrame(grid, fg_color=WHITE, border_color=BORDER,
                                border_width=1, corner_radius=14)
            card.grid(row=i // 4, column=i % 4, padx=8, pady=8, sticky="nsew")
            ctk.CTkLabel(card, text=label, text_color=MUTED).pack(anchor="w", padx=16, pady=(12, 0))
            ctk.CTkLabel(card, text=value, text_color=DARK,
                         font=("Segoe UI", 22, "bold")).pack(anchor="w", padx=16, pady=(0, 12))
        chart(self.body, "Monthly revenue", lambda a: a.plot(monthly.index, monthly.values,
                                                             color=GREEN, marker="o"))
        daily = df.groupby("date")["revenue"].sum()
        chart(self.body, "Daily sales", lambda a: a.plot(daily.index, daily.values,
                                                         color=DARK, linewidth=0.8))

    def dataset(self):
        button(self.body, "Choose CSV or Excel file", self.open_file).pack(anchor="w", padx=8)
        if self.raw is None:
            return
        columns = [str(c) for c in self.raw.columns]
        form = ctk.CTkFrame(self.body, fg_color=WHITE)
        form.pack(fill="x", padx=8, pady=8)
        self.mapping = {}
        for i, (key, hints) in enumerate(FIELDS.items()):
            guess = next((c for h in hints for c in columns if h in c.lower()), "(none)")
            ctk.CTkLabel(form, text=f"{key.title()} column", text_color=TEXT).grid(
                row=i // 4 * 2, column=i % 4, padx=10, sticky="w")
            self.mapping[key] = ctk.StringVar(value=guess)
            ctk.CTkOptionMenu(form, values=["(none)"] + columns, variable=self.mapping[key],
                              fg_color=GREEN, button_color=DARK).grid(
                row=i // 4 * 2 + 1, column=i % 4, padx=10, pady=(0, 8))
        self.dayfirst, self.dedupe = ctk.BooleanVar(), ctk.BooleanVar()
        for text, var in (("Dates are day-first (DD/MM/YYYY)", self.dayfirst),
                          ("Remove exact duplicate rows", self.dedupe)):
            ctk.CTkCheckBox(self.body, text=text, variable=var, text_color=TEXT,
                            fg_color=GREEN).pack(anchor="w", padx=8, pady=3)
        button(self.body, "Apply mapping", self.apply).pack(anchor="w", padx=8, pady=8)
        missing = int(self.raw.isna().sum().sum())
        ctk.CTkLabel(self.body, text=f"{len(self.raw):,} records, {len(columns)} columns, "
                     f"{missing:,} missing values", text_color=MUTED).pack(anchor="w", padx=8)
        table(self.body, columns, self.raw.head(50).astype(str).values, 12)

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[("Sales data", "*.csv *.xlsx *.xls")])
        if not path:
            return
        try:
            raw = engine.load(path)
            raw.columns = raw.columns.astype(str)
            self.raw, self.df, self.result = raw, None, None
            self.status.configure(text="File opened. Apply the column mapping.")
            self.show("Dataset")
        except Exception as exc:
            messagebox.showerror("Could not open file", str(exc))

    def apply(self):
        mapping = {k: v.get() for k, v in self.mapping.items() if v.get() != "(none)"}
        try:
            self.df, note = engine.clean(self.raw, mapping, self.dayfirst.get(), self.dedupe.get())
            self.result = None
            self.status.configure(text=note)
            self.show("Dashboard")
        except Exception as exc:
            messagebox.showerror("Check the mapping", str(exc))

    def forecasting(self):
        bar = ctk.CTkFrame(self.body, fg_color=WHITE)
        bar.pack(fill="x", padx=8)
        targets = ["revenue"] + (["quantity"] if self.df["quantity"].notna().any() else [])
        products = ["All products"]
        if self.df["product"].notna().any():
            products += self.df["product"].value_counts().head(50).index.tolist()
        options = [targets, list(engine.FREQ), list(engine.HORIZON),
                   ["Best model", "Seasonal Naive", *engine.MODELS, "ARIMA"], products]
        defaults = ["revenue", "Weekly", "90 days", "Best model", "All products"]
        self.choices = [ctk.StringVar(value=d) for d in defaults]
        for i, (values, var) in enumerate(zip(options, self.choices)):
            ctk.CTkOptionMenu(bar, values=values, variable=var, width=150, fg_color=GREEN,
                              button_color=DARK, dynamic_resizing=False).grid(
                row=0, column=i, padx=5, pady=10)
        self.run_button = button(self.body, "Train and forecast", self.run)
        self.run_button.pack(anchor="w", padx=8, pady=8)
        if self.result:
            self.show_result()

    def run(self):
        target, freq, horizon, choice, product = [v.get() for v in self.choices]
        product = None if product == "All products" else product
        df = self.df
        self.run_button.configure(state="disabled", text="Training...")

        def work():
            try:
                s = engine.series(df, target, freq, product)
                names = ["Seasonal Naive", *engine.MODELS, "ARIMA"]
                rows, tests, errors = engine.evaluate(s, freq, names)
                best = rows[0][0] if choice == "Best model" else choice
                if best not in tests:
                    raise ValueError("; ".join(errors))
                steps = max(1, round(engine.HORIZON[horizon] / engine.FREQ[freq][2]))
                future, low, high = engine.predict(best, s, steps, freq)
                mae = next(r[1] for r in rows if r[0] == best)
                engine.save_forecast(target, product, best, mae, future)
                self.jobs.put((df, (s, future, low, high, rows, tests[best], best, target), errors))
            except Exception as exc:
                self.jobs.put((df, exc, []))

        threading.Thread(target=work, daemon=True).start()

    def poll(self):
        if not self.jobs.empty():
            source, result, errors = self.jobs.get()
            if source is self.df:
                if isinstance(result, Exception):
                    messagebox.showerror("Forecast failed", str(result))
                else:
                    self.result = result
                    self.status.configure(text="Forecast saved to history. " + "; ".join(errors))
                if self.current in ("Forecasting", "Dashboard"):
                    self.show(self.current)
        self.after(100, self.poll)

    def show_result(self):
        s, future, low, high, rows, test, best, target = self.result
        previous = s.iloc[-len(future):]
        text = f"{best}: forecast total {future.sum():,.0f} ({target})"
        if len(previous) == len(future) and previous.sum():
            text += f", {(future.sum() / previous.sum() - 1) * 100:+.1f}% vs previous period"
        ctk.CTkLabel(self.body, text=text, text_color=DARK,
                     font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=8)

        def draw(axis):
            axis.plot(s.index, s.values, color=DARK, label="Actual")
            axis.plot(test.index, test.values, color="#F59E0B", label="Holdout prediction")
            axis.plot(future.index, future.values, color=GREEN, linestyle="--", label="Forecast")
            if low is not None:
                axis.fill_between(future.index, low, high, color=GREEN, alpha=0.15,
                                  label="95% interval")
            axis.legend(fontsize=8)

        chart(self.body, "Actual vs forecast", draw)
        table(self.body, ["Model", "MAE", "RMSE", "sMAPE %", "R²"],
              [(r[0], *(f"{x:,.2f}" for x in r[1:])) for r in rows], 7)
        residuals = s[test.index] - test
        chart(self.body, "Holdout residuals (actual minus predicted)",
              lambda a: a.bar(range(1, len(residuals) + 1), residuals.values, color=GREEN))
        output = pd.DataFrame({"Period": future.index.date, "Forecast": future.values})
        button(self.body, "Export forecast", lambda: export(output)).pack(anchor="w", padx=8)

    def ranking(self, *keys):
        found = False
        for key in keys:
            if not self.df[key].notna().any():
                continue
            found = True
            data = self.df.groupby(key)[["revenue", "quantity"]].sum(min_count=1)
            data = data.sort_values("revenue", ascending=False)
            top = data.head(10).iloc[::-1]
            chart(self.body, f"Top {key} by revenue",
                  lambda a: a.barh([str(i)[:30] for i in top.index], top["revenue"], color=GREEN))
            total = data["revenue"].sum()
            rows = [(name, f"{r.revenue:,.2f}",
                     "-" if pd.isna(r.quantity) else f"{r.quantity:,.0f}",
                     f"{r.revenue / total * 100:.1f}%" if total else "-")
                    for name, r in data.iterrows()]
            table(self.body, [key.title(), "Revenue", "Units", "Share"], rows)
            output = data.reset_index()
            button(self.body, f"Export {key} report",
                   lambda o=output: export(o)).pack(anchor="w", padx=8, pady=(0, 16))
        if not found:
            ctk.CTkLabel(self.body, text="Map the matching column on the Dataset page.",
                         text_color=MUTED).pack(pady=60)

    def history(self):
        columns = ["Created", "Target", "Product", "Model", "MAE", "Period", "Forecast"]
        rows = engine.history()
        table(self.body, columns, rows, 16)
        if not rows:
            return
        button(self.body, "Export history",
               lambda: export(pd.DataFrame(rows, columns=columns))).pack(anchor="w", padx=8, pady=4)

        def clear():
            if messagebox.askyesno("Clear history", "Delete all saved forecasts?"):
                engine.clear_history()
                self.show("History")

        button(self.body, "Clear history", clear).pack(anchor="w", padx=8, pady=4)


if __name__ == "__main__":
    ctk.set_appearance_mode("light")
    App().mainloop()
