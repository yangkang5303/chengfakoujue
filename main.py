import tkinter as tk
from tkinter import messagebox
import random
import math
import wave
import array
import subprocess
import tempfile
import os
import threading

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AUDIO_DIR = os.path.join(BASE_DIR, "audio")


def play_wav_file(path):
    """后台播放指定 wav 文件。"""
    try:
        subprocess.run(['afplay', path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def play_wav_file_async(path):
    """后台播放 wav，避免阻塞 Tk 主线程。"""
    threading.Thread(target=play_wav_file, args=(path,), daemon=True).start()


def play_formula_audio_async(a, b):
    """播放当前乘法题对应的口诀音频。"""
    left, right = sorted((a, b))
    audio_path = os.path.join(AUDIO_DIR, f"{left}x{right}.wav")
    if os.path.exists(audio_path):
        play_wav_file_async(audio_path)


def play_coin_sound():
    """生成并播放金币叮当声"""
    tmp_file = None
    try:
        # 生成短促、带高频泛音的金币叮当声
        sample_rate = 44100
        duration = 0.45
        samples = int(sample_rate * duration)
        
        # 创建音频数据
        audio_data = array.array('h', [0] * samples)
        
        # 两次很短的敲击，第二次稍高更轻，模拟硬币碰撞后的回响。
        strikes = [
            (0.00, 1.00, [1760, 2349, 3136, 4186, 5400]),
            (0.09, 0.55, [2093, 2794, 3729, 4978, 6200]),
        ]

        for i in range(samples):
            t = i / sample_rate
            value = 0

            for start, volume, frequencies in strikes:
                local_t = t - start
                if local_t < 0:
                    continue

                # 快速起音 + 快速衰减，避免听起来像持续的“嘟”。
                attack = min(local_t / 0.006, 1.0)
                body_decay = math.exp(-local_t * 18)
                sparkle_decay = math.exp(-local_t * 42)

                for idx, freq in enumerate(frequencies):
                    phase_wobble = math.sin(2 * math.pi * 23 * local_t) * 0.004
                    partial = math.sin(2 * math.pi * freq * (local_t + phase_wobble))
                    weight = 1 / (idx + 1)
                    decay = sparkle_decay if idx >= 2 else body_decay
                    value += partial * weight * decay * attack * volume

                # 很短的轻微噪声冲击，让开头更像硬币撞击。
                if local_t < 0.025:
                    value += random.uniform(-1, 1) * math.exp(-local_t * 95) * 0.18 * volume

            # 轻微限制峰值，避免爆音。
            value = max(-1.0, min(1.0, value * 0.55))
            audio_data[i] = int(value * 30000)
        
        # 创建临时WAV文件
        tmp_file = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
        tmp_file.close()
        
        with wave.open(tmp_file.name, 'w') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_data.tobytes())
        
        # 在macOS上播放声音
        subprocess.run(['afplay', tmp_file.name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass  # 如果播放失败，静默处理
    finally:
        if tmp_file is not None:
            try:
                os.unlink(tmp_file.name)
            except OSError:
                pass


def play_coin_sound_async():
    """后台播放音效，避免阻塞 Tk 主线程。"""
    threading.Thread(target=play_coin_sound, daemon=True).start()


def clear_window(master):
    """清空当前窗口内容。"""
    for widget in master.winfo_children():
        widget.destroy()


class FireworkEffect:
    """闪光粒子效果类"""
    def __init__(self, canvas):
        self.canvas = canvas
        self.particles = []
        self.running = False
        self.after_id = None
        self.firework_colors = [
            "#ff6b6b", "#ffd93d", "#6bcb77", "#4d96ff",
            "#ff6bcb", "#c56bff", "#ff9f43", "#00d2d3",
            "#ff4757", "#2ed573", "#1e90ff", "#ffa502"
        ]
    
    def launch(self, center_x, center_y):
        """在指定位置发射闪光粒子"""
        self.particles = []
        # 生成少量短促爆闪，避免持续时间过长。
        for _ in range(2):
            self._create_explosion(
                center_x + random.randint(-45, 45),
                center_y + random.randint(-45, 45)
            )
        self.running = True
        self._animate()
    
    def _create_explosion(self, x, y):
        """创建一次闪光粒子爆发"""
        num_particles = random.randint(30, 48)
        color = random.choice(self.firework_colors)
        for _ in range(num_particles):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(4, 12)
            particle = {
                'x': x,
                'y': y,
                'vx': math.cos(angle) * speed,
                'vy': math.sin(angle) * speed,
                'color': color,
                'size': random.randint(1, 3),
                'life': 1.0,
                'decay': random.uniform(0.055, 0.09)
            }
            self.particles.append(particle)
    
    def _animate(self):
        """动画循环"""
        if not self.running or not self.particles:
            self.running = False
            self.after_id = None
            try:
                self.canvas.delete("all")
            except tk.TclError:
                pass
            return
        
        try:
            self.canvas.delete("all")
        except tk.TclError:
            self.running = False
            self.after_id = None
            return
        
        alive_particles = []
        for p in self.particles:
            # 更新位置
            p['x'] += p['vx']
            p['y'] += p['vy']
            p['vy'] += 0.03  # 轻微重力效果
            p['vx'] *= 0.96  # 空气阻力
            p['vy'] *= 0.96
            p['life'] -= p['decay']
            
            if p['life'] > 0:
                alive_particles.append(p)
                tail = 2 + p['life'] * 4
                x1 = p['x'] - p['vx'] * tail
                y1 = p['y'] - p['vy'] * tail
                width = max(1, int(p['size'] * p['life'] * 1.6))
                try:
                    # 短光线 + 小亮点，避免大圆形水泡感。
                    self.canvas.create_line(
                        x1, y1, p['x'], p['y'],
                        fill=p['color'],
                        width=width,
                        capstyle=tk.ROUND
                    )
                    self.canvas.create_oval(
                        p['x'] - p['size'], p['y'] - p['size'],
                        p['x'] + p['size'], p['y'] + p['size'],
                        fill=p['color'], outline=""
                    )
                    if random.random() < p['life'] * 0.25:
                        sparkle = p['size'] + 2
                        self.canvas.create_line(
                            p['x'] - sparkle, p['y'], p['x'] + sparkle, p['y'],
                            fill="#ffffff", width=1
                        )
                        self.canvas.create_line(
                            p['x'], p['y'] - sparkle, p['x'], p['y'] + sparkle,
                            fill="#ffffff", width=1
                        )
                except tk.TclError:
                    self.running = False
                    self.after_id = None
                    return
        
        self.particles = alive_particles
        self.after_id = self.canvas.after(24, self._animate)

    def stop(self):
        """停止动画并取消尚未执行的回调。"""
        self.running = False
        if self.after_id is not None:
            try:
                self.canvas.after_cancel(self.after_id)
            except tk.TclError:
                pass
            self.after_id = None


class MultiplicationGame:
    # 配色方案
    BG_COLOR = "#1a1a2e"
    CARD_BG = "#16213e"
    PRIMARY_COLOR = "#0f3460"
    ACCENT_COLOR = "#e94560"
    TEXT_COLOR = "#ffffff"
    CORRECT_COLOR = "#2e7d32"
    WRONG_COLOR = "#c62828"
    CORRECT_TEXT = "#a5d6a7"
    WRONG_TEXT = "#ef9a9a"
    BUTTON_BG = "#e8e8e8"
    BUTTON_HOVER = "#d0d0d0"
    SCORE_COLOR = "#ffd700"
    FEEDBACK_DELAY_MS = 900
    
    def __init__(self, master, mode="practice", challenge_minutes=1, target_score=100, on_exit=None):
        # 初始化游戏界面和控件
        self.master = master
        self.mode = mode
        self.challenge_mode = mode == "challenge"
        self.challenge_minutes = challenge_minutes
        self.target_score = target_score
        self.remaining_seconds = max(1, int(challenge_minutes * 60))
        self.timer_after_id = None
        self.next_question_after_id = None
        self.game_over = False
        self.on_exit = on_exit

        self.master.title("🧮 九九乘法挑战")
        self.master.geometry("480x580")
        self.master.resizable(False, False)
        self.master.configure(bg=self.BG_COLOR)
        
        # 居中窗口
        self.master.update()
        x = (self.master.winfo_screenwidth() - 480) // 2
        y = (self.master.winfo_screenheight() - 580) // 2
        self.master.geometry(f"480x580+{x}+{y}")
        
        # 计分相关
        self.score = 0
        self.total_questions = 0
        self.correct_count = 0
        self.answer_enabled = True  # 防止答题期间重复点击
        
        # 顶部标题和分数区域
        top_frame = tk.Frame(master, bg=self.BG_COLOR)
        top_frame.pack(fill=tk.X, padx=20, pady=(15, 5))
        
        self.title_label = tk.Label(
            top_frame, 
            text="🧮 九九乘法挑战", 
            font=("Microsoft YaHei", 20, "bold"),
            fg=self.ACCENT_COLOR,
            bg=self.BG_COLOR
        )
        self.title_label.pack()
        
        # 分数显示栏
        score_frame = tk.Frame(master, bg=self.BG_COLOR)
        score_frame.pack(fill=tk.X, padx=40, pady=(5, 10))
        
        self.score_label = tk.Label(
            score_frame,
            text=f"⭐ 得分: {self.score}",
            font=("Microsoft YaHei", 14, "bold"),
            fg=self.SCORE_COLOR,
            bg=self.BG_COLOR
        )
        self.score_label.pack(side=tk.LEFT)

        self.timer_label = None
        if self.challenge_mode:
            self.timer_label = tk.Label(
                score_frame,
                text=self.format_time(self.remaining_seconds),
                font=("Microsoft YaHei", 13, "bold"),
                fg="#00d2d3",
                bg=self.BG_COLOR
            )
            self.timer_label.pack(side=tk.LEFT, padx=(24, 0))
        
        self.stats_label = tk.Label(
            score_frame,
            text=self.stats_text(),
            font=("Microsoft YaHei", 12),
            fg="#aaa",
            bg=self.BG_COLOR
        )
        self.stats_label.pack(side=tk.RIGHT)
        
        # 题目卡片区域
        card_frame = tk.Frame(master, bg=self.CARD_BG, highlightbackground="#e94560", highlightthickness=2)
        card_frame.pack(fill=tk.X, padx=40, pady=15)
        
        self.question_label = tk.Label(
            card_frame, 
            text="", 
            font=("Microsoft YaHei", 36, "bold"),
            fg=self.TEXT_COLOR,
            bg=self.CARD_BG,
            pady=25
        )
        self.question_label.pack()
        
        # 按钮区域
        self.buttons_frame = tk.Frame(master, bg=self.BG_COLOR)
        self.buttons_frame.pack(fill=tk.X, padx=40, pady=15)
        
        self.buttons = []
        for i in range(3):
            btn = tk.Button(
                self.buttons_frame, 
                text="", 
                font=("Microsoft YaHei", 20, "bold"),
                fg="#1a1a2e",
                bg=self.BUTTON_BG,
                activebackground=self.BUTTON_HOVER,
                activeforeground="#1a1a2e",
                height=2,
                width=12,
                relief=tk.FLAT,
                cursor="hand2",
                command=lambda idx=i: self.check_answer(idx)
            )
            btn.pack(pady=8, ipady=8)
            self.buttons.append(btn)
        
        # 底部状态栏
        self.status_frame = tk.Frame(master, bg=self.BG_COLOR)
        self.status_frame.pack(fill=tk.X, padx=20, pady=(10, 15))
        
        self.hint_label = tk.Label(
            self.status_frame,
            text="💡 选择一个答案",
            font=("Microsoft YaHei", 11),
            fg="#888",
            bg=self.BG_COLOR
        )
        self.hint_label.pack()

        self.back_button = tk.Button(
            self.status_frame,
            text="返回入口",
            font=("Microsoft YaHei", 10),
            fg="#ffffff",
            bg=self.PRIMARY_COLOR,
            activebackground="#1b4f8a",
            activeforeground="#ffffff",
            relief=tk.FLAT,
            cursor="hand2",
            command=self.exit_to_menu
        )
        self.back_button.pack(pady=(10, 0), ipadx=12, ipady=3)
        
        # 烟花画布（动态创建，不常驻）
        self.firework_canvas = None
        self.firework_effect = None
        
        self.next_question()
        if self.challenge_mode:
            self.update_timer()

    def format_time(self, seconds):
        """格式化倒计时。"""
        minutes = seconds // 60
        remaining = seconds % 60
        return f"⏱ {minutes:02d}:{remaining:02d}"

    def stats_text(self):
        """生成右上角统计文本。"""
        if self.challenge_mode:
            return f"🎯 {self.score}/{self.target_score}"
        return f"📊 {self.correct_count}/{self.total_questions}"

    def update_score_display(self):
        """更新分数和统计显示。"""
        self.score_label.config(text=f"⭐ 得分: {self.score}")
        self.stats_label.config(text=self.stats_text())

    def update_timer(self):
        """挑战模式倒计时。"""
        if self.game_over or not self.challenge_mode:
            return

        if self.timer_label is not None:
            self.timer_label.config(text=self.format_time(self.remaining_seconds))

        if self.remaining_seconds <= 0:
            self.end_challenge(False)
            return

        self.remaining_seconds -= 1
        self.timer_after_id = self.master.after(1000, self.update_timer)

    def cancel_pending_callbacks(self):
        """取消游戏页面尚未执行的回调。"""
        for after_id in (self.timer_after_id, self.next_question_after_id):
            if after_id is not None:
                try:
                    self.master.after_cancel(after_id)
                except tk.TclError:
                    pass
        self.timer_after_id = None
        self.next_question_after_id = None

    def exit_to_menu(self):
        """返回入口页。"""
        self.game_over = True
        self.cancel_pending_callbacks()
        if self.firework_canvas is not None:
            self._destroy_firework_canvas(self.firework_canvas)
        if self.on_exit is not None:
            self.on_exit()

    def end_challenge(self, success):
        """结束挑战模式。"""
        if self.game_over:
            return

        self.game_over = True
        self.cancel_pending_callbacks()
        for btn in self.buttons:
            btn.config(state=tk.DISABLED)

        if success:
            self.hint_label.config(text=f"挑战成功！得分 {self.score}", fg="#4caf50")
            messagebox.showinfo("挑战成功", f"达到目标 {self.target_score} 分！\n最终得分：{self.score}")
        else:
            self.hint_label.config(text=f"时间到！得分 {self.score}/{self.target_score}", fg="#f44336")
            messagebox.showinfo("挑战结束", f"时间到。\n最终得分：{self.score}\n目标分数：{self.target_score}")

        self.exit_to_menu()
    
    def on_button_enter(self, event):
        """鼠标悬停效果"""
        if self.answer_enabled:
            event.widget.config(bg=self.BUTTON_HOVER)
    
    def on_button_leave(self, event):
        """鼠标离开效果"""
        if self.answer_enabled:
            event.widget.config(bg=self.BUTTON_BG)
    
    def calculate_score(self):
        """根据题目难度计算得分：数字越大得分越多"""
        max_num = max(self.a, self.b)
        if max_num >= 8:
            return 30
        elif max_num >= 6:
            return 20
        elif max_num >= 4:
            return 15
        else:
            return 10
    
    def show_firework(self):
        """显示烟花效果 - 动态创建画布"""
        # 播放金币叮当声
        play_coin_sound_async()

        if self.firework_canvas is not None:
            self._destroy_firework_canvas(self.firework_canvas)
        
        # 创建全屏画布
        canvas = tk.Canvas(self.master, bg=self.BG_COLOR, highlightthickness=0)
        canvas.place(x=0, y=0, relwidth=1, relheight=1)
        
        center_x = self.master.winfo_width() // 2
        center_y = self.master.winfo_height() // 2
        
        # 创建烟花效果
        effect = FireworkEffect(canvas)
        self.firework_canvas = canvas
        self.firework_effect = effect
        effect.launch(center_x, center_y)
        
        # 闪光粒子动画结束后销毁画布
        self.master.after(self.FEEDBACK_DELAY_MS, lambda: self._destroy_firework_canvas(canvas))
    
    def _destroy_firework_canvas(self, canvas):
        """销毁烟花画布"""
        if self.firework_effect is not None:
            self.firework_effect.stop()
            self.firework_effect = None
        try:
            canvas.place_forget()
            canvas.destroy()
        except tk.TclError:
            pass
        if self.firework_canvas is canvas:
            self.firework_canvas = None

    def next_question(self):
        if self.game_over:
            return

        # 随机生成一道乘法题目和三个选项（其中一个为正确答案）
        self.a = random.randint(1, 9)
        self.b = random.randint(1, 9)
        self.answer = self.a * self.b
        self.question_label.config(text=f"{self.a} × {self.b} = ?")
        # 生成选项
        options = [self.answer]
        while len(options) < 3:
            wrong = random.randint(1, 81)
            if wrong != self.answer and wrong not in options:
                options.append(wrong)
        random.shuffle(options)
        self.correct_index = options.index(self.answer)
        self.answer_enabled = True
        for i, btn in enumerate(self.buttons):
            btn.config(text=str(options[i]), bg=self.BUTTON_BG, fg="#1a1a2e", state=tk.NORMAL)
            # 绑定鼠标悬停事件
            btn.bind("<Enter>", self.on_button_enter)
            btn.bind("<Leave>", self.on_button_leave)
        self.hint_label.config(text="💡 选择一个答案", fg="#888")

    def check_answer(self, idx):
        # 防止重复点击
        if self.game_over or not self.answer_enabled:
            return
        
        self.answer_enabled = False
        self.total_questions += 1
        
        # 禁用所有按钮
        for btn in self.buttons:
            btn.config(state=tk.DISABLED)

        # 答题后播放当前题目的乘法口诀音频。
        play_formula_audio_async(self.a, self.b)
        
        if idx == self.correct_index:
            # 回答正确
            earned_score = self.calculate_score()
            self.score += earned_score
            self.correct_count += 1
            self.buttons[idx].config(bg=self.CORRECT_COLOR, fg=self.CORRECT_TEXT)
            self.hint_label.config(text=f"✅ 正确！+{earned_score} 分", fg="#4caf50")
            
            # 触发烟花效果
            self.show_firework()
        else:
            # 回答错误
            self.buttons[idx].config(bg=self.WRONG_COLOR, fg=self.WRONG_TEXT)
            self.buttons[self.correct_index].config(bg=self.CORRECT_COLOR, fg=self.CORRECT_TEXT)
            self.hint_label.config(text=f"❌ 正确答案是 {self.answer}", fg="#f44336")
        
        # 更新分数显示
        self.update_score_display()

        if self.challenge_mode and self.score >= self.target_score:
            self.cancel_pending_callbacks()
            self.next_question_after_id = self.master.after(
                self.FEEDBACK_DELAY_MS,
                lambda: self.end_challenge(True)
            )
            return
        
        # 短暂停顿后自动进入下一题
        self.next_question_after_id = self.master.after(self.FEEDBACK_DELAY_MS, self.next_question)


class StartScreen:
    """游戏入口页。"""
    BG_COLOR = MultiplicationGame.BG_COLOR
    CARD_BG = MultiplicationGame.CARD_BG
    ACCENT_COLOR = MultiplicationGame.ACCENT_COLOR
    TEXT_COLOR = MultiplicationGame.TEXT_COLOR
    PRIMARY_COLOR = MultiplicationGame.PRIMARY_COLOR
    BUTTON_BG = MultiplicationGame.BUTTON_BG

    def __init__(self, master):
        self.master = master
        self.show()

    def show(self):
        """显示入口页。"""
        clear_window(self.master)
        self.master.title("🧮 九九乘法挑战")
        self.master.geometry("480x580")
        self.master.resizable(False, False)
        self.master.configure(bg=self.BG_COLOR)

        self.master.update()
        x = (self.master.winfo_screenwidth() - 480) // 2
        y = (self.master.winfo_screenheight() - 580) // 2
        self.master.geometry(f"480x580+{x}+{y}")

        tk.Label(
            self.master,
            text="🧮 九九乘法挑战",
            font=("Microsoft YaHei", 22, "bold"),
            fg=self.ACCENT_COLOR,
            bg=self.BG_COLOR
        ).pack(pady=(38, 10))

        tk.Label(
            self.master,
            text="选择模式",
            font=("Microsoft YaHei", 13),
            fg="#aaa",
            bg=self.BG_COLOR
        ).pack(pady=(0, 24))

        tk.Button(
            self.master,
            text="练习模式",
            font=("Microsoft YaHei", 18, "bold"),
            fg="#1a1a2e",
            bg=self.BUTTON_BG,
            activebackground="#d0d0d0",
            activeforeground="#1a1a2e",
            relief=tk.FLAT,
            cursor="hand2",
            command=self.start_practice
        ).pack(ipadx=54, ipady=12, pady=(0, 22))

        challenge_frame = tk.Frame(
            self.master,
            bg=self.CARD_BG,
            highlightbackground=self.ACCENT_COLOR,
            highlightthickness=2
        )
        challenge_frame.pack(fill=tk.X, padx=42, pady=8)

        tk.Label(
            challenge_frame,
            text="倒计时挑战",
            font=("Microsoft YaHei", 17, "bold"),
            fg=self.TEXT_COLOR,
            bg=self.CARD_BG
        ).pack(pady=(18, 14))

        form_frame = tk.Frame(challenge_frame, bg=self.CARD_BG)
        form_frame.pack(padx=26, pady=(0, 16), fill=tk.X)

        tk.Label(
            form_frame,
            text="分钟",
            font=("Microsoft YaHei", 12),
            fg="#ddd",
            bg=self.CARD_BG
        ).grid(row=0, column=0, sticky="w", pady=7)

        self.minutes_entry = tk.Entry(
            form_frame,
            font=("Microsoft YaHei", 14),
            justify=tk.CENTER,
            width=8,
            relief=tk.FLAT
        )
        self.minutes_entry.insert(0, "1")
        self.minutes_entry.grid(row=0, column=1, sticky="e", pady=7)

        tk.Label(
            form_frame,
            text="目标分",
            font=("Microsoft YaHei", 12),
            fg="#ddd",
            bg=self.CARD_BG
        ).grid(row=1, column=0, sticky="w", pady=7)

        self.target_entry = tk.Entry(
            form_frame,
            font=("Microsoft YaHei", 14),
            justify=tk.CENTER,
            width=8,
            relief=tk.FLAT
        )
        self.target_entry.insert(0, "100")
        self.target_entry.grid(row=1, column=1, sticky="e", pady=7)

        form_frame.columnconfigure(0, weight=1)
        form_frame.columnconfigure(1, weight=1)

        tk.Button(
            challenge_frame,
            text="开始挑战",
            font=("Microsoft YaHei", 15, "bold"),
            fg="#ffffff",
            bg=self.ACCENT_COLOR,
            activebackground="#ff5b76",
            activeforeground="#ffffff",
            relief=tk.FLAT,
            cursor="hand2",
            command=self.start_challenge
        ).pack(ipadx=42, ipady=9, pady=(0, 22))

    def start_practice(self):
        """进入练习模式。"""
        clear_window(self.master)
        MultiplicationGame(self.master, mode="practice", on_exit=self.show)

    def start_challenge(self):
        """进入倒计时挑战模式。"""
        try:
            minutes = float(self.minutes_entry.get())
            target_score = int(self.target_entry.get())
        except ValueError:
            messagebox.showwarning("输入有误", "分钟和目标分必须是数字。")
            return

        if minutes <= 0 or target_score <= 0:
            messagebox.showwarning("输入有误", "分钟和目标分必须大于 0。")
            return

        clear_window(self.master)
        MultiplicationGame(
            self.master,
            mode="challenge",
            challenge_minutes=minutes,
            target_score=target_score,
            on_exit=self.show
        )


if __name__ == "__main__":
    # 程序入口，启动游戏主循环
    root = tk.Tk()
    app = StartScreen(root)
    root.mainloop()
