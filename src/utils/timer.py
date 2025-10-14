import pygame

class Timer:
    """
    一个带暂停/继续的计时器：
    - start(): 开始
    - pause(): 暂停
    - resume(): 继续
    - toggle_pause(): 切换暂停/继续
    - reset(): 清零并停止
    - restart(): 在当前阈值下重新开始
    - if_overflow(): 是否达到阈值（倒计时结束）
    - elapsed(): 已用时（正计时，秒）
    - remaining(): 剩余时长（倒计时，秒，未设置阈值返回 None）
    - progress(): 进度比例（0~1，未设置阈值返回 None）
    """
    def __init__(self, threshold: float | None) -> None:
        """
        threshold: 目标时长（秒），可为 None 表示只做正计时
        """
        self.threshold = threshold
        self._running = False
        self._paused = False
        self._start_ms = 0          # 最近一次开始/继续的时间点（毫秒）
        self._accum_ms = 0          # 累积的已用时（毫秒，暂停时不变）

    # ---------- 基础状态 ----------
    @property
    def running(self) -> bool:
        return self._running

    @property
    def paused(self) -> bool:
        return self._paused

    # ---------- 控制 ----------
    def start(self) -> None:
        """从零开始计时。"""
        now = pygame.time.get_ticks()
        self._running = True
        self._paused = False
        self._start_ms = now
        self._accum_ms = 0

    def pause(self) -> None:
        """暂停（累积已用时，停止增加）。"""
        if self._running and not self._paused:
            now = pygame.time.get_ticks()
            self._accum_ms += now - self._start_ms
            self._paused = True

    def resume(self) -> None:
        """继续（从暂停恢复）。"""
        if self._running: 
            if self._paused:
                self._start_ms = pygame.time.get_ticks()
                self._paused = False
        else:
            self.start()

    def toggle_pause(self) -> None:
        if not self._running:
            return
        if self._paused:
            self.resume()
        else:
            self.pause()

    def reset(self) -> None:
        """停止并清零。"""
        self._running = False
        self._paused = False
        self._start_ms = 0
        self._accum_ms = 0

    def restart(self) -> None:
        """在当前 threshold 下从零重新开始。"""
        self.start()

    # ---------- 查询 ----------
    def _elapsed_ms(self) -> int:
        if not self._running:
            return 0
        if self._paused:
            return self._accum_ms
        now = pygame.time.get_ticks()
        return self._accum_ms + (now - self._start_ms)

    def elapsed(self) -> float:
        """已用时（秒，正计时）。"""
        return self._elapsed_ms() / 1000.0

    def remaining(self) -> float | None:
        """剩余时长（秒，倒计时）。未设置阈值则返回 None。"""
        if self.threshold is None:
            return None
        left = self.threshold - self.elapsed()
        return max(0.0, left)

    def progress(self) -> float | None:
        """
        进度（0~1）。未设置阈值返回 None。
        超过阈值时返回 1.0。
        """
        if self.threshold is None or self.threshold <= 0:
            return None
        return min(1.0, self.elapsed() / self.threshold)

    def if_overflow(self) -> bool:
        """
        是否达到/超过阈值（倒计时结束）。
        未设置阈值（None）时恒为 False。
        """
        if self.threshold is None:
            return False
        return self.elapsed() >= self.threshold
    
    @staticmethod
    def time_to_str(t: float|None) -> str:
        """将秒数转换为 mm:ss 格式的字符串"""
        if t is None:
            return "--:--"
        if t < 0:
            t = 0
        minutes = int(t) // 60
        seconds = int(t) % 60
        return f"{minutes:02}:{seconds:02}"

    def to_dict(self) -> dict:
        return {
            "threshold": self.threshold,
            "running": self._running,
            "paused": self._paused,
            "start_ms": self._start_ms,
            "accum_ms": self._accum_ms
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "Timer":
        timer = cls(data.get("threshold", None))
        timer._running = data.get("running", False)
        timer._paused = data.get("paused", False)
        timer._start_ms = data.get("start_ms", 0)
        timer._accum_ms = data.get("accum_ms", 0)
        return timer