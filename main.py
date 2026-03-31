import customtkinter as ctk
import ccxt
import threading
import time
import requests
import pandas as pd
import os
import platform
from dotenv import load_dotenv  # Библиотека для защиты токенов

# === ЗАГРУЗКА НАСТРОЕК (БЕЗОПАСНО) ===
load_dotenv()
# Если файла .env нет, код возьмет значения по умолчанию (твои текущие)
TG_TOKEN = os.getenv("TG_TOKEN", "8753796826:AAFBsJdrRkeCPQWbVawvnnKKDEJtBA3QGDs")
TG_CHAT_ID = os.getenv("TG_CHAT_ID", "@edgar_alerts_2026")

STABLES = ['USDC', 'FDUSD', 'TUSD', 'PAXG', 'BUSD', 'EUR', 'GBP', 'DAI', 'USDP', 'WBTC', 'WETH']

ctk.set_appearance_mode("dark")

def play_sound():
    try:
        if platform.system() == "Darwin": os.system('printf "\a"')
        else:
            import winsound
            winsound.Beep(800, 300)
    except: pass

def get_exchange_url(exchange_id, symbol):
    base = symbol.split('/')[0].upper()
    mapping = {
        'binance': f"https://www.binance.com/ru/trade/{base}_USDT",
        'bybit': f"https://www.bybit.com/en-US/trade/spot/{base}/USDT",
        'mexc': f"https://www.mexc.com/exchange/{base}_USDT",
        'okx': f"https://www.okx.com/ru/trade-spot/{base.lower()}-usdt",
        'kucoin': f"https://www.kucoin.com/trade/{base}-USDT",
        'gateio': f"https://www.gate.io/ru/trade/{base}_USDT",
        'bitget': f"https://www.bitget.com/ru/spot/{base}USDT",
        'huobi': f"https://www.htx.com/ru-ru/trade/{base.lower()}-usdt"
    }
    return mapping.get(exchange_id.lower(), f"https://www.google.com/search?q={exchange_id}+{base}")

class EdgarMasterBot(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("EDGAR OMNI V62.2 | ULTRA ARB 15%+")
        self.geometry("1600x900")
        self.is_running = False
        self.active_signals = {}
        self.arb_memory = {}
        
        self.grid_columnconfigure((1,2,3), weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(self, width=250)
        self.sidebar.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        
        ctk.CTkLabel(self.sidebar, text="EDGAR AI OMNI", font=("Arial", 22, "bold"), text_color="#00D2FF").pack(pady=15)
        self.min_p = self.add_input("Мин. Арбитраж %:", "15.0")
        self.take_profit = self.add_input("Take Profit %:", "1.5")
        self.stop_loss = self.add_input("Stop Loss %:", "0.8")
        self.min_wall_usd = self.add_input("Мин. Стена ($):", "250000")
        self.min_v = self.add_input("Мин. Объем 24ч $:", "500000")
        
        self.tf_menu = ctk.CTkOptionMenu(self.sidebar, values=["15m", "1h", "4h"])
        self.tf_menu.set("15m"); self.tf_menu.pack(pady=10)
        
        self.btn = ctk.CTkButton(self.sidebar, text="ЗАПУСТИТЬ AI", fg_color="#1f538d", height=50, command=self.toggle)
        self.btn.pack(pady=20, padx=10, fill="x")

        self.log_box = self.add_box(1, "AI АНАЛИТИКА", "#00D2FF")
        self.arb_box = self.add_box(2, "ULTRA АРБИТРАЖ (15%+)", "#00FF7F")
        self.fut_box = self.add_box(3, "SMART ФЬЮЧЕРСЫ", "#FF4500")

    def add_input(self, txt, val):
        ctk.CTkLabel(self.sidebar, text=txt).pack(); e = ctk.CTkEntry(self.sidebar, width=140, justify="center"); e.insert(0, val); e.pack(pady=5); return e

    def add_box(self, col, name, color):
        f = ctk.CTkFrame(self); f.grid(row=0, column=col, padx=5, pady=10, sticky="nsew")
        ctk.CTkLabel(f, text=name, font=("Arial", 14, "bold"), text_color=color).pack(pady=5)
        t = ctk.CTkTextbox(f, font=("Courier New", 12), text_color=color, fg_color="#0a0a0a")
        t.pack(padx=5, pady=5, fill="both", expand=True); return t

    def log(self, m):
        self.log_box.insert("end", f"[{time.strftime('%H:%M:%S')}] {m}\n"); self.log_box.see("end"); self.update_idletasks()

    def send_tg(self, msg):
        try:
            requests.post(f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage", 
                          json={"chat_id": TG_CHAT_ID, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": True}, timeout=5)
            play_sound()
        except: pass

    def toggle(self):
        self.is_running = not self.is_running
        self.btn.configure(text="СТОП" if self.is_running else "ЗАПУСТИТЬ AI", fg_color="#721c24" if self.is_running else "#1f538d")
        if self.is_running:
            self.settings = {'tf': self.tf_menu.get(), 'v_lim': float(self.min_v.get())}
            self.log("🤖 РЕЖИМ ULTRA-PROFIT АКТИВИРОВАН")
            threading.Thread(target=self.market_analyzer_loop, daemon=True).start()
            threading.Thread(target=self.work_arbitrage, daemon=True).start()
            threading.Thread(target=self.work_futures, daemon=True).start()

    def market_analyzer_loop(self):
        bn = ccxt.binance({'options': {'defaultType': 'future'}})
        while self.is_running:
            try:
                ohlcv = bn.fetch_ohlcv('BTC/USDT', timeframe='1h', limit=100)
                df = pd.DataFrame(ohlcv, columns=['t','o','h','l','c','v'])
                vol = (df['h'] - df['l']).tail(24).mean() / df['c'].iloc[-1] * 100
                
                arb_p = 15.0 if vol < 2.5 else 18.0 
                tp, sl, wall = (2.0, 1.0, 300000) if vol > 2.5 else (1.4, 0.7, 200000)

                self.min_p.delete(0, 'end'); self.min_p.insert(0, str(arb_p))
                self.settings.update({'tp': tp, 'sl': sl, 'wall_min': wall, 'p_lim': arb_p})
                
                self.send_tg(f"⚙️ <b>AI ОБНОВЛЕНИЕ</b>\nПорог арбитража: <b>{arb_p}%</b>\nФильтр: <b>ULTRA</b>")
                time.sleep(3600)
            except: time.sleep(60)

    def work_arbitrage(self):
        exs = {eid: getattr(ccxt, eid)({'enableRateLimit': True}) for eid in ['binance', 'bybit', 'okx', 'mexc', 'gateio', 'kucoin', 'bitget', 'huobi']}
        while self.is_running:
            try:
                prices = {}
                for name, ex in exs.items():
                    if not self.is_running: break
                    try:
                        tkrs = ex.fetch_tickers()
                        for sym, t in tkrs.items():
                            asset = sym.split('/')[0].upper()
                            if asset in STABLES or '/USDT' not in sym: continue
                            if t.get('last') and t.get('quoteVolume', 0) > self.settings['v_lim']:
                                if sym not in prices: prices[sym] = {}
                                prices[sym][name] = t['last']
                    except: continue
                
                for sym, p_map in prices.items():
                    if len(p_map) < 2: continue
                    if sym in self.arb_memory and (time.time() - self.arb_memory[sym]) < 3600: continue
                    
                    l_e = min(p_map, key=p_map.get); h_e = max(p_map, key=p_map.get)
                    diff = (p_map[h_e] - p_map[l_e]) / p_map[l_e] * 100
                    
                    if diff >= self.settings.get('p_lim', 15.0) and diff < 50:
                        asset = sym.split('/')[0]
                        msg = (f"🚀 <b>ULTRA ARBITRAGE: #{asset}</b>\n"
                               f"━━━━━━━━━━━━\n"
                               f"💰 <b>ПРОФИТ: +{diff:.2f}%</b>\n\n"
                               f"🟢 <a href='{get_exchange_url(l_e, sym)}'>КУПИТЬ на {l_e.upper()}</a>\n"
                               f"🔴 <a href='{get_exchange_url(h_e, sym)}'>ПРОДАТЬ на {h_e.upper()}</a>")
                        self.send_tg(msg)
                        self.arb_box.insert("end", f"🚀 {asset} +{diff:.2f}%\n"); self.arb_box.see("end")
                        self.arb_memory[sym] = time.time()
                time.sleep(30)
            except: time.sleep(10)

    def work_futures(self):
        bn = ccxt.binance({'options': {'defaultType': 'future'}, 'enableRateLimit': True})
        while self.is_running:
            try:
                markets = bn.load_markets()
                symbols = [s for s in markets if '/USDT:USDT' in s]
                for sym in symbols:
                    if not self.is_running: break
                    asset = sym.split('/')[0].upper()
                    if asset in STABLES: continue
                    try:
                        ohlcv = bn.fetch_ohlcv(sym, timeframe=self.settings['tf'], limit=50)
                        df = pd.DataFrame(ohlcv, columns=['t','o','h','l','c','v'])
                        curr_p = df['c'].iloc[-1]
                        delta = df['c'].diff(); gain = delta.where(delta > 0, 0).rolling(14).mean(); loss = -delta.where(delta < 0, 0).rolling(14).mean()
                        rsi = 100 - (100 / (1 + (gain / (loss + 1e-9)))).iloc[-1]
                        sma = df['c'].rolling(20).mean().iloc[-1]

                        if sym in self.active_signals:
                            data = self.active_signals[sym]
                            pnl = ((curr_p - data['entry']) / data['entry'] * 100) if data['side'] == "LONG" else ((data['entry'] - curr_p) / data['entry'] * 100)
                            if pnl >= self.settings['tp'] or pnl <= -self.settings['sl']:
                                self.send_tg(f"{'✅' if pnl > 0 else '🚨'} <b>RESULT: #{asset}</b>\n💰 {pnl:.2f}%")
                                del self.active_signals[sym]; continue

                        if sym not in self.active_signals:
                            ob = bn.fetch_order_book(sym, limit=20)
                            max_bid = max(ob['bids'], key=lambda x: x[1]); max_ask = max(ob['asks'], key=lambda x: x[1])
                            side, wall_usd = ("LONG", max_bid[0] * max_bid[1]) if max_bid[1] > max_ask[1] else ("SHORT", max_ask[0] * max_ask[1])

                            if wall_usd >= self.settings.get('wall_min', 250000):
                                if (side == "LONG" and rsi < 45 and curr_p > sma) or (side == "SHORT" and rsi > 55 and curr_p < sma):
                                    self.active_signals[sym] = {'entry': curr_p, 'side': side}
                                    self.send_tg(f"📈 <b>FUTURES: #{asset} | {side}</b>\n🐳 Стена: {wall_usd:,.0f}$\n🔗 <a href='https://www.binance.com/ru/futures/{asset}USDT'>BINANCE</a>")
                                    self.fut_box.insert("end", f"🔥 {asset} {side}\n"); self.fut_box.see("end")
                    except: continue
                time.sleep(1)
            except: time.sleep(5)

if __name__ == "__main__":
    EdgarMasterBot().mainloop()
