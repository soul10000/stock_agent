"""
AI股票智能体 - 服务器管理器
提供图形界面管理后端和前端服务
"""
import tkinter as tk
from tkinter import ttk, scrolledtext
import subprocess
import threading
import time
import os
import sys
from pathlib import Path
import webbrowser


class ServiceManager:
    def __init__(self, root):
        self.root = root
        self.root.title("AI股票智能体 - 服务器管理器")
        self.root.geometry("800x600")
        self.root.resizable(True, True)

        # 服务进程
        self.backend_process = None
        self.frontend_process = None

        # 日志监视线程
        self.log_threads = []

        self.setup_ui()
        self.check_services_status()

    def setup_ui(self):
        """设置UI界面"""
        # 主标题
        title_frame = tk.Frame(self.root, bg="#2C3E50", height=60)
        title_frame.pack(fill=tk.X)
        title_frame.pack_propagate(False)

        title_label = tk.Label(
            title_frame,
            text="AI股票智能体 - 服务器管理器",
            font=("微软雅黑", 16, "bold"),
            bg="#2C3E50",
            fg="white"
        )
        title_label.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        # 主容器
        main_container = tk.Frame(self.root, bg="#ECF0F1")
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 服务控制区域
        services_frame = tk.Frame(main_container, bg="#ECF0F1")
        services_frame.pack(fill=tk.X, pady=(0, 10))

        # 后端服务控制
        self.create_service_control(
            services_frame,
            "后端 API 服务",
            "http://localhost:8000",
            "http://localhost:8000/docs",
            "backend"
        )

        # 分隔线
        ttk.Separator(services_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)

        # 前端服务控制
        self.create_service_control(
            services_frame,
            "前端界面",
            "http://localhost:8501",
            None,
            "frontend"
        )

        # 全局控制按钮
        global_frame = tk.Frame(main_container, bg="#ECF0F1")
        global_frame.pack(fill=tk.X, pady=(0, 10))

        tk.Button(
            global_frame,
            text="全部启动",
            command=self.start_all,
            bg="#27AE60",
            fg="white",
            font=("微软雅黑", 11, "bold"),
            width=12,
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            global_frame,
            text="全部停止",
            command=self.stop_all,
            bg="#E74C3C",
            fg="white",
            font=("微软雅黑", 11, "bold"),
            width=12,
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            global_frame,
            text="刷新状态",
            command=self.check_services_status,
            bg="#3498DB",
            fg="white",
            font=("微软雅黑", 11),
            width=12,
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=5)

        # 日志显示区域
        log_frame = tk.Frame(main_container, bg="#ECF0F1")
        log_frame.pack(fill=tk.BOTH, expand=True)

        log_label = tk.Label(
            log_frame,
            text="服务日志",
            font=("微软雅黑", 11, "bold"),
            bg="#ECF0F1"
        )
        log_label.pack(anchor=tk.W)

        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            height=15,
            font=("Consolas", 9),
            bg="#1E1E1E",
            fg="#00FF00",
            insertbackground="white"
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)

        # 清空日志按钮
        clear_btn = tk.Button(
            log_frame,
            text="清空日志",
            command=self.clear_log,
            font=("微软雅黑", 9)
        )
        clear_btn.pack(anchor=tk.E, pady=(5, 0))

        # 状态栏
        self.status_bar = tk.Label(
            self.root,
            text="就绪",
            bd=1,
            relief=tk.SUNKEN,
            anchor=tk.W,
            bg="#BDC3C7"
        )
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        # 初始日志
        self.log("服务器管理器已启动")
        self.log(f"工作目录: {os.getcwd()}")

    def create_service_control(self, parent, name, url, doc_url, service_type):
        """创建服务控制面板"""
        frame = tk.Frame(parent, bg="white", relief=tk.RIDGE, bd=2)
        frame.pack(fill=tk.X, pady=5)

        # 左侧：服务名称和状态
        left_frame = tk.Frame(frame, bg="white")
        left_frame.pack(side=tk.LEFT, padx=10, pady=10)

        tk.Label(
            left_frame,
            text=name,
            font=("微软雅黑", 12, "bold"),
            bg="white"
        ).pack(anchor=tk.W)

        status_frame = tk.Frame(left_frame, bg="white")
        status_frame.pack(anchor=tk.W, pady=(5, 0))

        tk.Label(
            status_frame,
            text="状态:",
            font=("微软雅黑", 9),
            bg="white"
        ).pack(side=tk.LEFT)

        status_label = tk.Label(
            status_frame,
            text="未启动",
            font=("微软雅黑", 9, "bold"),
            fg="gray",
            bg="white"
        )
        status_label.pack(side=tk.LEFT, padx=(5, 0))

        setattr(self, f"{service_type}_status_label", status_label)

        # 中间：控制按钮
        mid_frame = tk.Frame(frame, bg="white")
        mid_frame.pack(side=tk.LEFT, padx=10)

        start_btn = tk.Button(
            mid_frame,
            text="启动",
            command=lambda: self.start_service(service_type),
            bg="#27AE60",
            fg="white",
            font=("微软雅黑", 10),
            width=8,
            cursor="hand2"
        )
        start_btn.pack(side=tk.LEFT, padx=2)

        stop_btn = tk.Button(
            mid_frame,
            text="停止",
            command=lambda: self.stop_service(service_type),
            bg="#E74C3C",
            fg="white",
            font=("微软雅黑", 10),
            width=8,
            cursor="hand2"
        )
        stop_btn.pack(side=tk.LEFT, padx=2)

        # 右侧：打开浏览器按钮
        right_frame = tk.Frame(frame, bg="white")
        right_frame.pack(side=tk.RIGHT, padx=10)

        if url:
            tk.Button(
                right_frame,
                text="打开页面",
                command=lambda: webbrowser.open(url),
                font=("微软雅黑", 9),
                cursor="hand2"
            ).pack(side=tk.LEFT, padx=2)

        if doc_url:
            tk.Button(
                right_frame,
                text="API文档",
                command=lambda: webbrowser.open(doc_url),
                font=("微软雅黑", 9),
                cursor="hand2"
            ).pack(side=tk.LEFT, padx=2)

    def log(self, message):
        """添加日志"""
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        self.status_bar.config(text=message)

    def clear_log(self):
        """清空日志"""
        self.log_text.delete(1.0, tk.END)

    def start_service(self, service_type):
        """启动服务"""
        if service_type == "backend":
            self.start_backend()
        elif service_type == "frontend":
            self.start_frontend()

    def stop_service(self, service_type):
        """停止服务"""
        if service_type == "backend":
            self.stop_backend()
        elif service_type == "frontend":
            self.stop_frontend()

    def start_backend(self):
        """启动后端服务"""
        if self.backend_process is not None:
            self.log("后端服务已在运行中")
            return

        try:
            self.log("正在启动后端服务...")
            self.backend_process = subprocess.Popen(
                [sys.executable, "-m", "backend.main"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                bufsize=1,
                universal_newlines=True,
                cwd=os.getcwd()
            )
            self.log("后端服务启动成功 (PID: {})".format(self.backend_process.pid))

            # 启动日志监视线程
            thread = threading.Thread(
                target=self.monitor_output,
                args=(self.backend_process, "后端"),
                daemon=True
            )
            thread.start()
            self.log_threads.append(thread)

            time.sleep(1)
            self.check_services_status()

        except Exception as e:
            self.log(f"启动后端服务失败: {str(e)}")

    def start_frontend(self):
        """启动前端服务"""
        if self.frontend_process is not None:
            self.log("前端服务已在运行中")
            return

        try:
            self.log("正在启动前端服务...")
            self.frontend_process = subprocess.Popen(
                [sys.executable, "-m", "streamlit", "run", "frontend/streamlit_app.py"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                bufsize=1,
                universal_newlines=True,
                cwd=os.getcwd()
            )
            self.log("前端服务启动成功 (PID: {})".format(self.frontend_process.pid))

            # 启动日志监视线程
            thread = threading.Thread(
                target=self.monitor_output,
                args=(self.frontend_process, "前端"),
                daemon=True
            )
            thread.start()
            self.log_threads.append(thread)

            time.sleep(1)
            self.check_services_status()

        except Exception as e:
            self.log(f"启动前端服务失败: {str(e)}")

    def stop_backend(self):
        """停止后端服务"""
        if self.backend_process is None:
            self.log("后端服务未运行")
            return

        try:
            self.log("正在停止后端服务...")
            self.backend_process.terminate()
            self.backend_process.wait(timeout=5)
            self.backend_process = None
            self.log("后端服务已停止")
            self.check_services_status()
        except Exception as e:
            self.log(f"停止后端服务失败: {str(e)}")

    def stop_frontend(self):
        """停止前端服务"""
        if self.frontend_process is None:
            self.log("前端服务未运行")
            return

        try:
            self.log("正在停止前端服务...")
            self.frontend_process.terminate()
            self.frontend_process.wait(timeout=5)
            self.frontend_process = None
            self.log("前端服务已停止")
            self.check_services_status()
        except Exception as e:
            self.log(f"停止前端服务失败: {str(e)}")

    def start_all(self):
        """启动所有服务"""
        self.start_backend()
        time.sleep(2)
        self.start_frontend()

    def stop_all(self):
        """停止所有服务"""
        self.stop_frontend()
        self.stop_backend()

    def check_services_status(self):
        """检查服务状态"""
        # 检查后端状态
        if self.backend_process is not None and self.backend_process.poll() is None:
            self.backend_status_label.config(text="运行中", fg="#27AE60")
        else:
            self.backend_status_label.config(text="已停止", fg="#E74C3C")
            if self.backend_process is not None and self.backend_process.poll() is not None:
                self.backend_process = None

        # 检查前端状态
        if self.frontend_process is not None and self.frontend_process.poll() is None:
            self.frontend_status_label.config(text="运行中", fg="#27AE60")
        else:
            self.frontend_status_label.config(text="已停止", fg="#E74C3C")
            if self.frontend_process is not None and self.frontend_process.poll() is not None:
                self.frontend_process = None

    def monitor_output(self, process, service_name):
        """监控服务输出"""
        try:
            for line in process.stdout:
                if line.strip():
                    self.log(f"[{service_name}] {line.strip()}")
        except:
            pass

    def on_closing(self):
        """窗口关闭事件"""
        if self.backend_process or self.frontend_process:
            if tk.messagebox.askokcancel("退出", "服务仍在运行，确定要退出吗？"):
                self.stop_all()
                self.root.destroy()
        else:
            self.root.destroy()


def main():
    """主函数"""
    root = tk.Tk()
    app = ServiceManager(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()
