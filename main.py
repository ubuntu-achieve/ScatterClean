import sys
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import tkinter as tk
from tkinter import filedialog, ttk
from scipy.optimize import curve_fit
import warnings

# --- 1. 全局样式设置 ---
plt.rcParams['font.family'] = 'Times New Roman'
plt.rcParams['font.sans-serif'] = ['Times New Roman']
plt.rcParams['mathtext.fontset'] = 'stix'
plt.rcParams['font.size'] = 12
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['xtick.direction'] = 'in'
plt.rcParams['ytick.direction'] = 'in'
warnings.filterwarnings('ignore')

# 定义颜色常量
COLOR_INFO = "#4caf50"    # 绿色
COLOR_WARN = "#ff9800"    # 橙黄色 (为了白字可读性，选用深黄/橙)
COLOR_ERR  = "#f44336"    # 红色

def get_resource_path(relative_path):
    """获取资源文件的绝对路径，兼容开发环境和 Nuitka 打包后的环境"""
    # Nuitka 打包后，__file__ 指向的是解压后的临时目录中的脚本位置
    # os.path.dirname(__file__) 在打包后通常是有效的
    # 但为了更稳健，可以检查 Nuitka 特有的属性
    if "__compiled__" in globals():
        # 打包后的运行路径（临时文件夹）
        base_path = os.path.dirname(__file__)
    else:
        # 开发环境的运行路径
        base_path = os.path.abspath(".")
    
    return os.path.join(base_path, relative_path)


class ToastMessage(tk.Label):
    """ 弹幕消息控件 """
    def __init__(self, master, text, duration=2000, color=COLOR_INFO):
        super().__init__(master, text=text, bg=color, fg="white", 
                         padx=20, pady=10, 
                         font=("Times New Roman", 14, "bold"))
        self.duration = duration

    def show(self):
        self.place(relx=0.5, rely=0.1, anchor="center")
        self.lift()
        self.after(self.duration, self.destroy)

class DataSelectorDialog(tk.Toplevel):
    """ 美观的数据选择弹窗 """
    def __init__(self, parent, file_path, is_excel=False):
        super().__init__(parent)
        self.title("Select Data Source")
        self.geometry("450x400") # 稍微调大整体尺寸
        self.resizable(False, False)
        
        # 居中显示
        x = parent.winfo_rootx() + (parent.winfo_width() // 2) - 225
        y = parent.winfo_rooty() + (parent.winfo_height() // 2) - 175
        self.geometry(f"+{x}+{y}")
        
        self.file_path = file_path
        self.is_excel = is_excel
        self.result = None 
        self.excel_file = None
        
        # 字体微调
        self.font_label = ("Times New Roman", 12)
        self.font_btn = ("Times New Roman", 11, "bold")
        # 增加下拉框内容字体大小，撑开高度
        self.font_combo = ("Times New Roman", 13) 
        
        self._init_ui()
        self._load_initial_metadata()
        
        self.transient(parent)
        self.grab_set()
        self.parent = parent

    def _init_ui(self):
        # 主容器
        main_frame = tk.Frame(self, bg="white", padx=25, pady=25)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        tk.Label(main_frame, text="Data Configuration", font=("Times New Roman", 18, "bold"), 
                 bg="white", fg="#333").pack(pady=(0, 20))

        # 统一样式配置
        pack_opts = {'fill': tk.X, 'pady': (5, 15), 'ipady': 4} # ipady=4 关键：增加内部高度
        
        # Sheet 选择
        self.frame_sheet = tk.Frame(main_frame, bg="white")
        tk.Label(self.frame_sheet, text="Select Sheet:", font=self.font_label, bg="white").pack(anchor="w")
        self.combo_sheet = ttk.Combobox(self.frame_sheet, state="readonly", font=self.font_combo)
        self.combo_sheet.pack(**pack_opts)
        self.combo_sheet.bind("<<ComboboxSelected>>", self._on_sheet_change)
        
        # 列选择区域
        self.frame_cols = tk.Frame(main_frame, bg="white")
        self.frame_cols.pack(fill=tk.X)
        
        # X轴
        tk.Label(self.frame_cols, text="X Column:", font=self.font_label, bg="white").pack(anchor="w")
        self.combo_x = ttk.Combobox(self.frame_cols, state="readonly", font=self.font_combo)
        self.combo_x.pack(**pack_opts)
        
        # Y轴
        tk.Label(self.frame_cols, text="Y Column:", font=self.font_label, bg="white").pack(anchor="w")
        self.combo_y = ttk.Combobox(self.frame_cols, state="readonly", font=self.font_combo)
        self.combo_y.pack(**pack_opts)

        # 按钮
        btn_frame = tk.Frame(main_frame, bg="white")
        btn_frame.pack(fill=tk.X, side=tk.BOTTOM, pady=(10, 0))
        
        tk.Button(btn_frame, text="Confirm", command=self._confirm, bg="#4caf50", fg="white", 
                  font=self.font_btn, relief="flat", padx=20, pady=5).pack(side=tk.RIGHT, padx=5)
        
        tk.Button(btn_frame, text="Cancel", command=self._cancel, bg="#e0e0e0", fg="#333", 
                  font=self.font_btn, relief="flat", padx=20, pady=5).pack(side=tk.RIGHT)

    def _load_initial_metadata(self):
        try:
            if self.is_excel:
                self.excel_file = pd.ExcelFile(self.file_path)
                sheets = self.excel_file.sheet_names
                self.frame_sheet.pack(fill=tk.X) 
                self.combo_sheet['values'] = sheets
                self.combo_sheet.current(0)
                self._on_sheet_change(None) 
            else:
                self.frame_sheet.pack_forget() 
                df_iter = pd.read_csv(self.file_path, nrows=5)
                self._update_cols(df_iter.columns.tolist())
        except Exception as e:
            tk.messagebox.showerror("Error", f"Metadata Error:\n{str(e)}")
            self.destroy()

    def _on_sheet_change(self, event):
        if not self.excel_file: return
        sheet = self.combo_sheet.get()
        df_iter = pd.read_excel(self.file_path, sheet_name=sheet, nrows=5)
        self._update_cols(df_iter.columns.tolist())

    def _update_cols(self, columns):
        self.combo_x['values'] = columns
        self.combo_y['values'] = columns
        if len(columns) >= 2:
            self.combo_x.current(0)
            self.combo_y.current(1)
        elif len(columns) == 1:
            self.combo_x.current(0)
            self.combo_y.current(0)

    def _confirm(self):
        if self.is_excel:
            self.result = (self.combo_sheet.get(), self.combo_x.get(), self.combo_y.get())
        else:
            self.result = (None, self.combo_x.get(), self.combo_y.get())
        self.destroy()

    def _cancel(self):
        self.result = None
        self.destroy()

class DataCleanerFinal:
    def __init__(self, root):
        self.root = root
        self.root.title("Data Cleaner")
        self.root.geometry("1300x900")
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # 图标
        # icon_path = os.path.join("img", "scatter.ico")
        icon_path = get_resource_path(os.path.join("img", "scatter.ico"))
        if os.path.exists(icon_path):
            try: self.root.iconbitmap(icon_path)
            except: pass

        # 数据与状态
        self.df = None
        self.original_df = None
        self.mask = None 
        self.x_col = None
        self.y_col = None
        
        self.history_stack = [] 
        self.redo_stack = []
        
        self.poly_verts = []
        self.poly_completed = False
        self.selected_index = None
        
        self.manual_xlim = None 
        self.manual_ylim = None 
        
        # 变量
        self.fit_type = tk.StringVar(value="Linear")
        self.param_a = tk.StringVar()
        self.param_b = tk.StringVar()
        self.param_c = tk.StringVar()
        self.threshold_var = tk.StringVar(value="")
        self.log_x_var = tk.BooleanVar(value=False)
        self.log_y_var = tk.BooleanVar(value=False)

        # 样式字体
        self.font_ui_bold = ("Times New Roman", 11, "bold")
        self.font_ui_header = ("Times New Roman", 14, "bold")

        self._init_ui()

    def on_closing(self):
        self.root.quit()
        self.root.destroy()
        sys.exit(0)

    def _init_ui(self):
        paned = tk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        left_panel = tk.Frame(paned, width=320, bg="#f5f5f5")
        right_panel = tk.Frame(paned, bg="white")
        paned.add(left_panel, minsize=300)
        paned.add(right_panel, stretch="always")

        self._create_left_panel(left_panel)
        self._create_right_panel(right_panel)

        self.root.bind("<Control-z>", self.undo)
        self.root.bind("<Control-Z>", self.redo)
        self.root.bind("<Control-Shift-z>", self.redo)

    def _create_left_panel(self, parent):
        pad_opts = {'padx': 10, 'pady': 5}
        btn_opts = {'font': self.font_ui_bold, 'height': 1}
        
        # 1. Reset
        frame_top = tk.Frame(parent, bg="#f5f5f5")
        frame_top.pack(fill=tk.X, pady=10)
        tk.Button(frame_top, text="RESET ALL", command=self.reset_all, 
                  bg="#ffccbc", fg="red", font=("Times New Roman", 12, "bold")).pack(fill=tk.X, padx=10)

        # 2. Data
        frame_data = tk.LabelFrame(parent, text="Data Source", font=self.font_ui_header, bg="#f5f5f5")
        frame_data.pack(fill=tk.X, **pad_opts)
        tk.Button(frame_data, text="Import Excel/CSV", command=self.load_data, bg="#e1f5fe", **btn_opts).pack(fill=tk.X, **pad_opts)
        tk.Button(frame_data, text="Swap X / Y", command=self.swap_xy, **btn_opts).pack(fill=tk.X, **pad_opts)

        # 3. Axis
        frame_axis = tk.LabelFrame(parent, text="Axis Control", font=self.font_ui_header, bg="#f5f5f5")
        frame_axis.pack(fill=tk.X, **pad_opts)
        tk.Button(frame_axis, text="Set Range (Min/Max)", command=self.open_axis_dialog, **btn_opts).pack(fill=tk.X, **pad_opts)
        
        f_log = tk.Frame(frame_axis, bg="#f5f5f5")
        f_log.pack(fill=tk.X, padx=10, pady=2)
        tk.Checkbutton(f_log, text="Log X-Axis", variable=self.log_x_var, 
                       command=lambda: self.update_plot(reset_view=True), font=self.font_ui_bold, bg="#f5f5f5").pack(side=tk.LEFT, expand=True)
        tk.Checkbutton(f_log, text="Log Y-Axis", variable=self.log_y_var, 
                       command=lambda: self.update_plot(reset_view=True), font=self.font_ui_bold, bg="#f5f5f5").pack(side=tk.LEFT, expand=True)

        # 4. Fitting
        frame_fit = tk.LabelFrame(parent, text="Curve Fitting", font=self.font_ui_header, bg="#f5f5f5")
        frame_fit.pack(fill=tk.X, **pad_opts)

        models = [("Linear (y=ax+b)", "Linear"), ("Exp (y=a*e^bx)", "Exponential"),
                  ("Log (y=a*ln(x)+b)", "Logarithmic"), ("Poly (y=ax^2+bx+c)", "Polynomial")]
        for text, mode in models:
            tk.Radiobutton(frame_fit, text=text, variable=self.fit_type, value=mode, 
                           command=lambda: self.update_plot(reset_view=False), 
                           bg="#f5f5f5", font=("Times New Roman", 10, "bold"), anchor="w").pack(fill=tk.X, padx=10)

        sub_frame = tk.Frame(frame_fit, bg="#f5f5f5")
        sub_frame.pack(fill=tk.X, padx=10, pady=5)
        def create_param(row, label, var):
            tk.Label(sub_frame, text=f"{label} =", font=("Times New Roman", 12), bg="#f5f5f5").grid(row=row, column=0, sticky="e")
            e = tk.Entry(sub_frame, textvariable=var, width=8, font=self.font_ui_bold)
            e.grid(row=row, column=1, padx=5, pady=2)
            e.bind("<Return>", lambda e: self.update_plot(reset_view=False))
            return e
        create_param(0, "a", self.param_a); create_param(1, "b", self.param_b); create_param(2, "c", self.param_c)
        tk.Label(sub_frame, text="(Empty = Auto)", font=("Times New Roman", 9), bg="#f5f5f5", fg="gray").grid(row=3, column=0, columnspan=2)
        tk.Button(frame_fit, text="Update Fit", command=lambda: self.update_plot(reset_view=False), bg="#e8f5e9", **btn_opts).pack(fill=tk.X, **pad_opts)

        # 5. Filter
        frame_filter = tk.LabelFrame(parent, text="Filter & Highlight", font=self.font_ui_header, bg="#f5f5f5")
        frame_filter.pack(fill=tk.X, **pad_opts)
        f_inner = tk.Frame(frame_filter, bg="#f5f5f5")
        f_inner.pack(fill=tk.X, padx=5)
        tk.Label(f_inner, text="Max Residual:", font=self.font_ui_bold, bg="#f5f5f5").pack(side=tk.LEFT)
        e_th = tk.Entry(f_inner, textvariable=self.threshold_var, width=8, font=self.font_ui_bold)
        e_th.pack(side=tk.LEFT, padx=5)
        e_th.bind("<Return>", lambda e: self.update_plot(reset_view=False))
        tk.Label(frame_filter, text="*Mark points RED if deviation > val", font=("Times New Roman", 10), fg="#555", bg="#f5f5f5").pack(anchor="w", padx=5)

        # 6. Export
        frame_exp = tk.LabelFrame(parent, text="Export", font=self.font_ui_header, bg="#f5f5f5")
        frame_exp.pack(fill=tk.X, **pad_opts)
        tk.Button(frame_exp, text="Save Data (CSV)", command=self.export_data, **btn_opts).pack(fill=tk.X, **pad_opts)
        tk.Button(frame_exp, text="Save Plot (Img)", command=self.export_image, **btn_opts).pack(fill=tk.X, **pad_opts)

        tk.Label(parent, text="Ctrl+Z: Undo | Right-Click: Polygon", font=("Times New Roman", 10), bg="#f5f5f5").pack(side=tk.BOTTOM, pady=10)

    def _create_right_panel(self, parent):
        self.fig, self.ax = plt.subplots(figsize=(6, 5))
        self.fig.subplots_adjust(left=0.12, bottom=0.12, right=0.95, top=0.92)
        self.canvas = FigureCanvasTkAgg(self.fig, master=parent)
        self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.toolbar = NavigationToolbar2Tk(self.canvas, parent)
        self.toolbar.update()
        self.canvas.mpl_connect('button_press_event', self.on_click)
        self.canvas.mpl_connect('key_press_event', self.on_key)

    def show_toast(self, msg, msg_type="info"):
        """ 
        type: "info" (green), "warning" (yellow/orange), "error" (red)
        """
        color_map = {"info": COLOR_INFO, "warning": COLOR_WARN, "error": COLOR_ERR}
        color = color_map.get(msg_type, COLOR_INFO)
        ToastMessage(self.canvas.get_tk_widget(), msg, color=color).show()

    def reset_all(self):
        if self.original_df is None: return
        self.mask = np.ones(len(self.original_df), dtype=bool)
        self.history_stack = []
        self.redo_stack = []
        self.poly_verts = []
        self.poly_completed = False
        self.selected_index = None
        self.manual_xlim = None
        self.manual_ylim = None
        self.log_x_var.set(False)
        self.log_y_var.set(False)
        self.threshold_var.set("")
        self.param_a.set(""); self.param_b.set(""); self.param_c.set("")
        self.update_plot(reset_view=True)
        self.show_toast("System Reset Completed", "info")

    def load_data(self):
        file_path = filedialog.askopenfilename(filetypes=[("Data Files", "*.csv *.xlsx *.xls")])
        if not file_path: return

        try:
            # 1. 预检查：是否需要弹出选择框
            need_popup = False
            is_excel = False
            
            if file_path.endswith('.csv'):
                # 读第一行检查列数
                df_peek = pd.read_csv(file_path, nrows=1)
                if df_peek.shape[1] > 2:
                    need_popup = True
            else:
                is_excel = True
                xl = pd.ExcelFile(file_path)
                if len(xl.sheet_names) > 1:
                    need_popup = True
                else:
                    # 单 Sheet，检查列数
                    df_peek = pd.read_excel(file_path, sheet_name=0, nrows=1)
                    if df_peek.shape[1] > 2:
                        need_popup = True

            # 2. 获取加载参数
            sheet_name = 0
            use_cols = None # 默认全读
            
            if need_popup:
                # 弹出自定义对话框
                dialog = DataSelectorDialog(self.root, file_path, is_excel)
                self.root.wait_window(dialog) # 等待窗口关闭
                
                if dialog.result is None: 
                    self.show_toast("Loading Cancelled", "warning")
                    return # 用户点击了取消
                
                sel_sheet, sel_x, sel_y = dialog.result
                if is_excel: sheet_name = sel_sheet
                use_cols = [sel_x, sel_y] # 只读取这两列
            else:
                # 默认读取前两列
                use_cols = [0, 1]

            # 3. 正式加载数据
            if is_excel:
                self.df = pd.read_excel(file_path, sheet_name=sheet_name, usecols=use_cols)
            else:
                self.df = pd.read_csv(file_path, usecols=use_cols)

            if self.df.shape[1] < 2: 
                raise ValueError("Selected data must have at least 2 columns")

            # 确保列名正确 (如果use_cols传入的是列名，df的columns就是列名)
            self.original_df = self.df.copy()
            self.x_col = self.df.columns[0]
            self.y_col = self.df.columns[1]

            # 4. 重置视图
            self.reset_all()
            self.show_toast("Data Loaded Successfully", "info")

        except Exception as e:
            self.show_toast(f"Load Error: {str(e)}", "error")
            print(e)

    def open_axis_dialog(self):
        if self.df is None: return
        win = tk.Toplevel(self.root)
        win.title("Set Axis Range")
        win.geometry("350x220")
        
        # 居中弹窗
        x = self.root.winfo_rootx() + 100
        y = self.root.winfo_rooty() + 100
        win.geometry(f"+{x}+{y}")

        font_dlg = ("Times New Roman", 12)
        cur_xlim = self.ax.get_xlim()
        cur_ylim = self.ax.get_ylim()
        
        grid_opts = {'padx':10, 'pady':10}
        
        tk.Label(win, text="X Min:", font=font_dlg).grid(row=0, column=0, **grid_opts)
        x_min = tk.Entry(win, font=font_dlg); x_min.insert(0, f"{cur_xlim[0]:.4g}"); x_min.grid(row=0, column=1)
        tk.Label(win, text="X Max:", font=font_dlg).grid(row=1, column=0, **grid_opts)
        x_max = tk.Entry(win, font=font_dlg); x_max.insert(0, f"{cur_xlim[1]:.4g}"); x_max.grid(row=1, column=1)
        tk.Label(win, text="Y Min:", font=font_dlg).grid(row=2, column=0, **grid_opts)
        y_min = tk.Entry(win, font=font_dlg); y_min.insert(0, f"{cur_ylim[0]:.4g}"); y_min.grid(row=2, column=1)
        tk.Label(win, text="Y Max:", font=font_dlg).grid(row=3, column=0, **grid_opts)
        y_max = tk.Entry(win, font=font_dlg); y_max.insert(0, f"{cur_ylim[1]:.4g}"); y_max.grid(row=3, column=1)
        
        def apply():
            try:
                self.manual_xlim = (float(x_min.get()), float(x_max.get()))
                self.manual_ylim = (float(y_min.get()), float(y_max.get()))
                self.update_plot(reset_view=False)
                win.destroy()
            except ValueError:
                self.show_toast("Invalid Number Input", "warning")

        def reset_range():
            self.manual_xlim = None
            self.manual_ylim = None
            self.update_plot(reset_view=True)
            win.destroy()

        btn_frame = tk.Frame(win)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=10)
        tk.Button(btn_frame, text="Apply", command=apply, bg="#e8f5e9", width=10).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Auto Reset", command=reset_range, width=10).pack(side=tk.LEFT, padx=5)

    def swap_xy(self):
        if self.df is None: return
        self.x_col, self.y_col = self.y_col, self.x_col
        self._reset_interact()
        self.update_plot(reset_view=True)

    def _reset_interact(self):
        self.poly_verts = []
        self.poly_completed = False
        self.selected_index = None

    def push_history(self):
        self.history_stack.append(self.mask.copy())
        self.redo_stack.clear()

    def undo(self, event=None):
        if not self.history_stack:
            self.show_toast("No History", "warning")
            return
        self.redo_stack.append(self.mask.copy())
        self.mask = self.history_stack.pop()
        self._reset_interact()
        self.update_plot(reset_view=False)
        self.show_toast("Undo Action", "info")

    def redo(self, event=None):
        if not self.redo_stack: return
        self.history_stack.append(self.mask.copy())
        self.mask = self.redo_stack.pop()
        self._reset_interact()
        self.update_plot(reset_view=False)
        self.show_toast("Redo Action", "info")

    def update_plot(self, reset_view=False):
        if self.df is None: return

        prev_xlim = self.ax.get_xlim()
        prev_ylim = self.ax.get_ylim()
        has_prev_plot = len(self.ax.collections) > 0

        self.ax.clear()
        
        use_log_x = self.log_x_var.get()
        use_log_y = self.log_y_var.get()
        if use_log_x: self.ax.set_xscale('log')
        if use_log_y: self.ax.set_yscale('log')
        
        self.ax.minorticks_on()
        self.ax.tick_params(which='major', length=6, width=1.5)
        self.ax.tick_params(which='minor', length=3, width=1)
        self.ax.grid(True, which='major', linestyle='-', alpha=0.6)
        self.ax.grid(True, which='minor', linestyle=':', alpha=0.3)

        raw_x = self.df[self.x_col].values
        raw_y = self.df[self.y_col].values
        
        valid_mask = np.isfinite(pd.to_numeric(raw_x, errors='coerce')) & \
                     np.isfinite(pd.to_numeric(raw_y, errors='coerce'))
        if use_log_x: valid_mask &= (raw_x > 0)
        if use_log_y: valid_mask &= (raw_y > 0)
        
        active_indices = np.where(self.mask & valid_mask)[0]
        
        if len(active_indices) == 0:
            self.canvas.draw()
            return

        x_data = raw_x[active_indices].astype(float)
        y_data = raw_y[active_indices].astype(float)

        fit_res = self._fit_model(x_data, y_data)
        colors = ['#87CEEB'] * len(x_data)
        
        if fit_res['success']:
            try:
                th_str = self.threshold_var.get()
                if th_str:
                    th = float(th_str)
                    resid = np.abs(y_data - fit_res['y_pred'])
                    outliers = resid > th
                    colors = np.array(colors)
                    colors[outliers] = 'red'
            except: pass

        self.ax.scatter(x_data, y_data, c=colors, edgecolors='black', s=45, zorder=2)
        
        if self.selected_index in active_indices:
            sx = self.df.loc[self.selected_index, self.x_col]
            sy = self.df.loc[self.selected_index, self.y_col]
            self.ax.scatter([sx], [sy], c='yellow', edgecolors='black', s=120, marker='*', zorder=4)

        if fit_res['success']:
            if use_log_x: x_line = np.geomspace(min(x_data), max(x_data), 200)
            else: x_line = np.linspace(min(x_data), max(x_data), 200)
            y_line = fit_res['func'](x_line, *fit_res['popt'])
            self.ax.plot(x_line, y_line, color='#006699', linewidth=2.5, zorder=1)
            
            text_str = f"{fit_res['eq_str']}\n$R^2 = {fit_res['r2']:.4f}$"
            self.ax.text(0.05, 0.95, text_str, 
                         transform=self.ax.transAxes, verticalalignment='top',
                         fontdict={'family': 'Times New Roman', 'size': 14},
                         bbox=dict(boxstyle='round', facecolor='white', alpha=0.9, edgecolor='gray'))
        elif fit_res.get('msg'):
            self.show_toast(f"Fit Failed: {fit_res['msg']}", "warning")

        if self.poly_verts:
            px, py = zip(*self.poly_verts)
            if self.poly_completed:
                self.ax.fill(px, py, color='red', alpha=0.15)
                self.ax.plot(list(px)+[px[0]], list(py)+[py[0]], 'r-', lw=2)
            else:
                self.ax.plot(px, py, 'r--', lw=1)
                self.ax.scatter(px, py, c='red', s=20)

        # 视窗锁定逻辑
        if self.manual_xlim:
            self.ax.set_xlim(self.manual_xlim)
        elif not reset_view and has_prev_plot:
            self.ax.set_xlim(prev_xlim)
        else:
            full_raw_x = self.df[self.x_col].values
            full_mask = np.isfinite(pd.to_numeric(full_raw_x, errors='coerce'))
            if use_log_x: full_mask &= (full_raw_x > 0)
            if np.any(full_mask):
                valid_full_x = full_raw_x[full_mask]
                xmin, xmax = np.min(valid_full_x), np.max(valid_full_x)
                if xmin == xmax: margin = 0.5
                else: margin = (xmax - xmin) * 0.05
                self.ax.set_xlim(xmin - margin, xmax + margin)

        if self.manual_ylim:
            self.ax.set_ylim(self.manual_ylim)
        elif not reset_view and has_prev_plot:
            self.ax.set_ylim(prev_ylim)
        else:
            full_raw_y = self.df[self.y_col].values
            full_mask_y = np.isfinite(pd.to_numeric(full_raw_y, errors='coerce'))
            if use_log_y: full_mask_y &= (full_raw_y > 0)
            if np.any(full_mask_y) and not use_log_y:
                valid_full_y = full_raw_y[full_mask_y]
                ymin, ymax = np.min(valid_full_y), np.max(valid_full_y)
                margin = (ymax - ymin) * 0.05 if ymax!=ymin else 0.5
                self.ax.set_ylim(ymin - margin, ymax + margin)

        self.ax.set_xlabel(self.x_col, fontdict={'family': 'Times New Roman', 'size': 14})
        self.ax.set_ylabel(self.y_col, fontdict={'family': 'Times New Roman', 'size': 14})
        for label in (self.ax.get_xticklabels() + self.ax.get_yticklabels()):
            label.set_fontname('Times New Roman')
            label.set_fontsize(12)

        self.canvas.draw()

    def _fit_model(self, x, y):
        mode = self.fit_type.get()
        pa, pb, pc = [self._get_val(v) for v in (self.param_a, self.param_b, self.param_c)]
        
        try:
            if mode == "Linear":
                func = lambda x,a,b: a*x+b; guess = [1, 0]; fixed = [pa, pb]
                eq_fmt = "y = {:.4f}x + {:.4f}"
            elif mode == "Polynomial":
                func = lambda x,a,b,c: a*x**2+b*x+c; guess = [0, 0, 0]; fixed = [pa, pb, pc]
                eq_fmt = "y = {:.4f}$x^2$ + {:.4f}x + {:.4f}"
            elif mode == "Exponential":
                func = lambda x,a,b: a*np.exp(b*x); guess = [1, 0.1]; fixed = [pa, pb]
                eq_fmt = "y = {:.4f}$e^{{{:.4f}x}}$"
            elif mode == "Logarithmic":
                if np.any(x <= 0): return {'success':False, 'msg':"x<=0"}
                func = lambda x,a,b: a*np.log(x)+b; guess = [1, 0]; fixed = [pa, pb]
                eq_fmt = "y = {:.4f}ln(x) + {:.4f}"
            
            bounds_min, bounds_max = [], []
            for i, val in enumerate(fixed):
                if val is not None:
                    guess[i] = val
                    bounds_min.append(val - 1e-9); bounds_max.append(val + 1e-9)
                else:
                    bounds_min.append(-np.inf); bounds_max.append(np.inf)
            
            popt, _ = curve_fit(func, x, y, p0=guess, bounds=(bounds_min, bounds_max), maxfev=5000)
            y_pred = func(x, *popt)
            ss_res = np.sum((y - y_pred)**2)
            ss_tot = np.sum((y - np.mean(y))**2)
            r2 = 1 - (ss_res/ss_tot) if ss_tot!=0 else 0
            eq_str = eq_fmt.format(*popt).replace("+ -", "- ")
            return {'success':True, 'func':func, 'popt':popt, 'r2':r2, 'eq_str':eq_str, 'y_pred':y_pred}
        except Exception as e:
            return {'success':False, 'msg':str(e)}

    def _get_val(self, var):
        try: return float(var.get())
        except: return None

    def on_click(self, event):
        if event.inaxes != self.ax or self.toolbar.mode != "": return
        if event.button == 3: 
            if self.poly_completed: self.poly_verts = []; self.poly_completed = False
            self.poly_verts.append((event.xdata, event.ydata))
            self.selected_index = None
            self.update_plot(reset_view=False)
        elif event.button == 1: 
            if len(self.poly_verts)>=3 and not self.poly_completed:
                self.poly_completed = True
                self.update_plot(reset_view=False)
            elif not self.poly_completed:
                self._select_one(event.xdata, event.ydata)

    def _select_one(self, x, y):
        act = np.where(self.mask)[0]
        if len(act)==0: return
        cx = self.df.loc[act, self.x_col]
        cy = self.df.loc[act, self.y_col]
        xlim, ylim = self.ax.get_xlim(), self.ax.get_ylim()
        dx = (cx - x) / (xlim[1]-xlim[0])
        dy = (cy - y) / (ylim[1]-ylim[0])
        dist = dx**2 + dy**2
        if dist.min() < 0.005: 
            self.selected_index = dist.idxmin()
            self.poly_verts = []
            self.update_plot(reset_view=False)
        else:
            if self.selected_index: self.selected_index=None; self.update_plot(reset_view=False)

    def on_key(self, event):
        if event.key == 'delete':
            self.push_history()
            deleted = False
            if self.poly_completed:
                from matplotlib.path import Path
                path = Path(self.poly_verts)
                pts = self.df[[self.x_col, self.y_col]].values
                is_in = path.contains_points(pts)
                self.mask &= (~is_in)
                self.poly_verts = []; self.poly_completed = False
                deleted = True
            elif self.selected_index is not None:
                self.mask[self.selected_index] = False
                self.selected_index = None
                deleted = True
            
            if deleted: self.update_plot(reset_view=False)
            else: self.history_stack.pop()
        
        elif event.key == 'escape':
            self.poly_verts = []; self.poly_completed = False; self.selected_index = None
            self.update_plot(reset_view=False)

    def export_data(self):
        if self.df is None: return
        path = filedialog.asksaveasfilename(defaultextension=".csv")
        if path:
            o = self.original_df.copy()
            o.loc[~self.mask, :] = np.nan
            o.to_csv(path, index=False)
            self.show_toast("Data Saved Successfully", "info")

    def export_image(self):
        if self.df is None: return
        path = filedialog.asksaveasfilename(defaultextension=".png")
        if path:
            self.fig.savefig(path, dpi=300)
            self.show_toast("Image Saved Successfully", "info")

if __name__ == "__main__":
    root = tk.Tk()
    app = DataCleanerFinal(root)
    root.mainloop()