import customtkinter as ctk
import ccxt
import threading
import time
import requests
import webbrowser

ctk.set_appearance_mode("dark")

# === ТВОИ ДАННЫЕ ===
TG_TOKEN = "ВАШ_ТОКЕН"
TG_CHAT_ID = "@edgar_alerts_2026"

# Расширенный список ссылок для быстрого доступа
EXCHANGE_URLS = {
    'binance': 'https://www.binance.com/ru/trade/BTC_USDT?type=spot',
    'bybit': 'https://www.bybit.com/en-US/trade/spot/BTC/USDT',
    'okx': 'https://www.okx.com/trade-spot/btc-usdt',
    'gateio': 'https://www.gate.io/trade/BTC_USDT',
    'mexc': 'https://www.mexc.com/exchange/BTC_USDT',
    'kucoin': 'https://www.kucoin.com/trade/BTC-USDT',
    'bitget': 'https://www.bitget.com/spot/BTCUSDT',
    'huobi': 'https://www.htx.com/ru-ru/trade/btc_usdt'
}

def get_url(exchange, symbol, m_type='spot'):
    base = symbol.split('/')[0].split(':')[0].upper()
    quote = "USDT" # Базовая котировка для большинства ссылок
    
    if exchange == 'binance':
        if m_type == 'spot': return f"https://www.binance.com/ru/trade/{base}_{quote}?type=spot"
        return f"https://www.binance.com/ru/futures/{base}{quote}"
    elif exchange == 'bybit':
        return f"https://www.bybit.com/en-US/trade/spot/{base}/{quote}"
    elif exchange == 'mexc':
        return f"https://www.mexc.com/exchange/{base}_{quote}"
    elif exchange == 'okx':
        return f"https://www.okx.com/trade-spot/{base.lower()}-{quote.lower()}"
    elif exchange == 'gateio':
        return f"https://www.gate.io/trade/{base}_{quote}"
    elif exchange == 'kucoin':
        return f"https://www.kucoin.com/trade/{base}-{quote}"
    elif exchange == 'bitget':
        return f"https://www.bitget.com/spot/{base}{quote}"
    elif exchange == 'huobi':
        return f"https://www.htx.com/ru-ru/trade/{base.lower()}_{quote.lower()}"
    return f"https://www.google.com/search?q={exchange}+{base}+trading"

class EdgarMasterBot(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("EDGAR OMNI-SCANNER V35.9 (10 EXCHANGES)")
        self.geometry("1600x900")
        self.is_running = False
        
        self.grid_columnconfigure((1,2,3), weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- SIDEBAR ---
        self.sidebar = ctk.CTkFrame(self, width=250)
        self.sidebar.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        
        ctk.CTkLabel(self.sidebar, text="EDGAR OMNI", font=("Arial", 24, "bold"), text_color="#00D2FF").pack(pady=20)
        
        self.min_p = self.add_input("Профит %:", "1.5")
        self.min_v = self.add_input("Объем 24ч $:", "50000")
        
        ctk.CTkLabel(self.sidebar, text="Таймфрейм Фьючи:").pack()
        self.tf_menu = ctk.CTkOptionMenu(self.sidebar, values=["1m", "5m", "15m", "1h"])
        self.tf_menu.set("15m"); self.tf_menu.pack(pady=5)
        
        self.pause = self.add_input("Пауза (мин):", "2")

        self.btn = ctk.CTkButton(self.sidebar, text="ЗАПУСТИТЬ ВСЁ", fg_color="#1f538d", height=50, font=("Arial", 16, "bold"), command=self.toggle)
        self.btn.pack(pady=20, padx=10, fill="x")

        # Список бирж (арбитраж)
        self.ex_ids = ['binance', 'bybit', 'okx', 'mexc', 'gateio', 'kucoin', 'bitget', 'huobi', 'kraken', 'cryptocom']

        # --- ВЫВОД ---
        self.log_box = self.add_box(1, "СИСТЕМНЫЙ ЛОГ", "white")
        self.arb_box = self.add_box(2, "АРБИТРАЖ (10 БИРЖ)", "#00FF7F")
        self.fut_box = self.add_box(3, "ФЬЮЧЕРСЫ (BINANCE ALL)", "#FF4500")

    def add_input(self, txt, val):
        ctk.CTkLabel(self.sidebar, text=txt).pack()
        e = ctk.CTkEntry(self.sidebar, width=140, justify="center"); e.insert(0, val); e.pack(pady=5); return e

    def add_box(self, col, name, color):
        frame = ctk.CTkFrame(self)
        frame.grid(row=0, column=col, padx=5, pady=10, sticky="nsew")
        ctk.CTkLabel(frame, text=name, font=("Arial", 14, "bold"), text_color=color).pack(pady=5)
        t = ctk.CTkTextbox(frame, font=("Courier New", 12), text_color=color, fg_color="#0a0a0a")
        t.pack(padx=5, pady=5, fill="both", expand=True); return t

    def log(self, m):
        self.log_box.insert("end", f"[{time.strftime('%H:%M:%S')}] {m}\n"); self.log_box.see("end")

    def toggle(self):
        self.is_running = not self.is_running
        self.btn.configure(text="СТОП" if self.is_running else "ЗАПУСТИТЬ ВСЁ", fg_color="#721c24" if self.is_running else "#1f538d")
        if self.is_running:
            threading.Thread(target=self.work_arbitrage, daemon=True).start()
            threading.Thread(target=self.work_futures, daemon=True).start()
            self.log(">>> OMNI-SCAN ЗАПУЩЕН")

    def send_tg(self, msg):
        try: requests.post(f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage", 
                           json={"chat_id": TG_CHAT_ID, "text": msg, "parse_mode": "HTML"}, timeout=5)
        except: pass

    def work_arbitrage(self):
        exs = {}
        for eid in self.ex_ids:
            try: exs[eid] = getattr(ccxt, eid)({'enableRateLimit': True, 'timeout': 20000})
            except: pass

        while self.is_running:
            try:
                p_lim = float(self.min_p.get().replace(',', '.')); v_lim = float(self.min_v.get().replace(',', '.'))
                prices = {}

                for name, ex in exs.items():
                    if not self.is_running: break
                    try:
                        tkrs = ex.fetch_tickers()
                        for sym, t in tkrs.items():
                            if '/USDT' in sym and t.get('last') and t.get('quoteVolume', 0) > v_lim:
                                if sym not in prices: prices[sym] = {}
                                prices[sym][name] = t['last']
                    except: continue

                for sym, p_map in prices.items():
                    if len(p_map) < 2: continue
                    low_e = min(p_map, key=p_map.get); high_e = max(p_map, key=p_map.get)
                    diff = (p_map[high_e] - p_map[low_e]) / p_map[low_e] * 100
                    
                    if p_lim <= diff < 30:
                        self.arb_box.insert("end", f"✅ {sym} +{diff:.2f}%\n{low_e} -> {high_e}\n\n"); self.arb_box.see("end")
                        l_buy = get_url(low_e, sym); l_sell = get_url(high_e, sym)
                        msg = f"🚀 <b>АРБИТРАЖ</b>\n{sym} | <b>+{diff:.2f}%</b>\n🛒 <a href='{l_buy}'>BUY {low_e.upper()}</a>\n💰 <a href='{l_sell}'>SELL {high_ex.upper()}</a>"
                        self.send_tg(msg)
                
                self.log(f"Арбитраж: проверено {len(prices)} пар")
                time.sleep(float(self.pause.get()) * 60)
            except: time.sleep(15)

    def work_futures(self):
        bn = ccxt.binance({'options': {'defaultType': 'future'}, 'enableRateLimit': True})
        while self.is_running:
            try:
                tf = self.tf_menu.get(); mkts = bn.load_markets()
                symbols = [s for s in mkts if '/USDT:USDT' in s]
                
                for sym in symbols:
                    if not self.is_running: break
                    try:
                        ohlcv = bn.fetch_ohlcv(sym, timeframe=tf, limit=31)
                        if len(ohlcv) < 31: continue
                        curr_p = ohlcv[-1][4]; curr_v = ohlcv[-1][5]
                        highs = [x[2] for x in ohlcv[:-1]]; lows = [x[3] for x in ohlcv[:-1]]
                        avg_v = sum([x[5] for x in ohlcv[:-1]]) / 30
                        
                        if curr_p > max(highs) and curr_v > (avg_v * 1.2):
                            dir_txt = "LONG 🟢"
                        elif curr_p < min(lows) and curr_v > (avg_v * 1.2):
                            dir_txt = "SHORT 🔴"
                        else: continue

                        self.fut_box.insert("end", f"🔥 {sym} | {dir_txt}\n"); self.fut_box.see("end")
                        f_link = get_url('binance', sym, 'future')
                        self.send_tg(f"🔥 <b>FUTURES ({tf})</b>\n{sym}: <b>{dir_txt}</b>\n🔗 <a href='{f_link}'>BINANCE</a>")
                    except: continue
                
                self.log("Фьючерсы: цикл завершен")
                time.sleep(float(self.pause.get()) * 60)
            except: time.sleep(15)

if __name__ == "__main__":
    EdgarMasterBot().mainloop()