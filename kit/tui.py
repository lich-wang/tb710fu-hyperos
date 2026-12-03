"""文字界面：只用 ANSI 转义序列和 Platform 的逐键读取，Windows 和 macOS 画出来一模一样。

全屏界面用备用屏幕；运行 tb710fu.py 时退回普通屏幕（它要打印长输出、要用户输入确认词），结束后再回来。
"""
import sys, unicodedata

from platform_layer import Key

ESC = '\x1b['
RESET, BOLD, DIM, REV = ESC + '0m', ESC + '1m', ESC + '2m', ESC + '7m'
COLORS = {'red': ESC + '31m', 'green': ESC + '32m', 'yellow': ESC + '33m', 'blue': ESC + '34m',
          'cyan': ESC + '36m', 'grey': ESC + '90m', None: ''}


def width(s):
    return sum(2 if unicodedata.east_asian_width(c) in ('W', 'F') else 0 if unicodedata.combining(c) else 1
               for c in s)


def fit(s, w):
    """Cut `s` to `w` columns and pad it to exactly `w`."""
    out, used = [], 0
    for c in s:
        cw = width(c)
        if used + cw > w:
            if w - used >= 1 and out:
                out[-1] = '…' if width(out[-1]) == 1 else out[-1]
            break
        out.append(c)
        used += cw
    return ''.join(out) + ' ' * (w - used)


def wrap(s, w):
    lines = []
    for para in s.split('\n'):
        cur, used = '', 0
        for c in para:
            cw = width(c)
            if used + cw > w:
                lines.append(cur)
                cur, used = '', 0
                if c == ' ':
                    continue
            cur += c
            used += cw
        lines.append(cur)
    return lines


class Screen:
    def __init__(self, plat):
        self.p = plat
        self.active = False

    def out(self, s):
        sys.__stdout__.write(s)
        sys.__stdout__.flush()

    def enter(self):
        if not self.active:
            self.out(ESC + '?1049h' + ESC + '?25l')        # alternate screen, hide cursor
            self.active = True

    def leave(self):
        if self.active:
            self.out(ESC + '?25h' + ESC + '?1049l')
            self.active = False

    # ---------------------------------------------------------------- frame
    def frame(self, title, header, body, footer):
        """header / body: [(text, color, bold)], drawn inside one box that fills the terminal."""
        cols, rows = self.p.term_size()
        w = cols - 2
        buf = [ESC + 'H']

        def line(text='', color=None, bold=False, rev=False):
            style = (BOLD if bold else '') + (REV if rev else '') + COLORS.get(color, '')
            buf.append('│' + style + fit(' ' + text, w) + RESET + '│' + ESC + 'K\r\n')

        t = f' {title} '
        buf.append('╭─' + BOLD + t + RESET + '─' * max(0, w - 1 - width(t)) + '╮' + ESC + 'K\r\n')
        for item in header:
            line(*item)
        buf.append('├' + '─' * w + '┤' + ESC + 'K\r\n')
        room = rows - 4 - len(header)
        for item in body[:room]:
            line(*item)
        for _ in range(room - len(body)):
            line()
        f = f' {footer} '
        buf.append('╰─' + DIM + f + RESET + '─' * max(0, w - 1 - width(f)) + '╯' + ESC + 'J')
        self.out(''.join(buf))

    # ---------------------------------------------------------------- widgets
    def menu(self, title, header_fn, items, footer, refresh=1.5, start=0):
        """items: [(key, text, enabled)]. Returns the chosen key, or None for Esc / q.
        header_fn() is called again every `refresh` seconds (device status)."""
        self.enter()
        sel = start
        typed = ''
        header = header_fn()
        with self.p.raw_keys():
            while True:
                body = []
                for i, (key, text, enabled) in enumerate(items):
                    if key is None:
                        body.append((text, 'grey', False, False))
                        continue
                    mark = '▶' if i == sel else ' '
                    body.append((f'{mark} {key:>2}  {text}', None if enabled else 'grey', i == sel, i == sel))
                self.frame(title, header, body, footer + (f'   输入：{typed}' if typed else ''))
                k = self.p.read_key(refresh)
                if k is None:
                    header = header_fn()
                    continue
                if k == Key.UP:
                    sel = self._step(items, sel, -1)
                elif k == Key.DOWN:
                    sel = self._step(items, sel, +1)
                elif k == Key.ENTER:
                    if typed:
                        hit = [i for i, it in enumerate(items) if it[0] == typed]
                        typed = ''
                        if hit:
                            sel = hit[0]
                            return items[sel][0]
                        continue
                    return items[sel][0]
                elif k == Key.ESC:
                    return None
                elif k == Key.BACKSPACE:
                    typed = typed[:-1]
                elif isinstance(k, str) and k.isprintable():
                    typed += k.lower()
                    keys = [it[0] for it in items if it[0]]
                    if typed in keys and not any(x != typed and x.startswith(typed) for x in keys):
                        sel = [it[0] for it in items].index(typed)
                        typed = ''
                        return items[sel][0]
                    if not any(x.startswith(typed) for x in keys):
                        typed = ''

    @staticmethod
    def _step(items, sel, d):
        n = len(items)
        for _ in range(n):
            sel = (sel + d) % n
            if items[sel][0] is not None:
                return sel
        return sel

    def message(self, title, lines, footer='按回车返回', keys=(Key.ENTER, Key.ESC)):
        """lines: [(text, color, bold)] or str. Waits for one of `keys`; returns it."""
        self.enter()
        if isinstance(lines, str):
            lines = [(l, None, False) for l in lines.split('\n')]
        cols, _ = self.p.term_size()
        body = []
        for text, color, bold in lines:
            for l in wrap(text, cols - 4):
                body.append((l, color, bold))
        with self.p.raw_keys():
            while True:
                self.frame(title, [], body, footer)
                k = self.p.read_key(5)
                if k is None:
                    continue
                if k in keys or (isinstance(k, str) and k.lower() in keys):
                    return k.lower() if isinstance(k, str) and len(k) == 1 else k

    def wait(self, title, lines_fn, footer, done_fn, interval=0.5):
        """Redraw lines_fn() until done_fn() returns something truthy (returned) or Esc (returns None)."""
        self.enter()
        cols, _ = self.p.term_size()
        with self.p.raw_keys():
            while True:
                r = done_fn()
                if r:
                    return r
                body = []
                for text, color, bold in lines_fn():
                    for l in wrap(text, cols - 4):
                        body.append((l, color, bold))
                self.frame(title, [], body, footer)
                if self.p.read_key(interval) == Key.ESC:
                    return None
