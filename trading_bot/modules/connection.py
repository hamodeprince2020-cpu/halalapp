"""وحدة التهيئة والاتصال الآمن مع Bybit API"""
import logging
import time
from typing import Optional, Dict, List
from pybit.unified_trading import HTTP
import config

logger = logging.getLogger(__name__)

class BybitConnection:
    """إدارة الاتصال مع Bybit API"""
    
    def __init__(self):
        """تهيئة الاتصال"""
        self.session = None
        self.is_connected = False
        self.testnet = config.USE_TESTNET
        self.max_retries = 3
        self.retry_delay = 5  # ثواني
        
        mode = 'Testnet' if self.testnet else 'Mainnet'
        logger.info(f'🔧 تهيئة الاتصال بـ Bybit ({mode})')
    
    def connect(self) -> bool:
        """إنشاء اتصال آمن مع Bybit"""
        try:
            # تحديد عنوان API
            api_url = config.BYBIT_TESTNET_URL if self.testnet else config.BYBIT_MAINNET_URL
            
            # إنشاء الاتصال
            self.session = HTTP(
                testnet=self.testnet,
                api_key=config.BYBIT_API_KEY,
                api_secret=config.BYBIT_API_SECRET,
            )
            
            # التحقق من الاتصال
            if self.health_check():
                self.is_connected = True
                logger.info('✅ تم الاتصال بـ Bybit بنجاح')
                return True
            else:
                logger.error('❌ فشل التحقق من الاتصال')
                return False
                
        except Exception as e:
            logger.error(f'❌ خطأ في الاتصال بـ Bybit: {e}')
            self.is_connected = False
            return False
    
    def health_check(self) -> bool:
        """التحقق من صحة الاتصال"""
        try:
            # اختبار بسيط: جلب وقت الخادم
            response = self.session.get_server_time()
            
            if response['retCode'] == 0:
                server_time = response['result']['timeSecond']
                logger.info(f'✅ Bybit Health Check: OK (Server Time: {server_time})')
                return True
            else:
                logger.error(f'❌ Health Check Failed: {response}')
                return False
                
        except Exception as e:
            logger.error(f'❌ خطأ في Health Check: {e}')
            return False
    
    def reconnect(self) -> bool:
        """إعادة الاتصال مع إعادة المحاولة التلقائية"""
        logger.info('🔄 محاولة إعادة الاتصال...')
        
        for attempt in range(1, self.max_retries + 1):
            logger.info(f'🔄 محاولة {attempt}/{self.max_retries}')
            
            if self.connect():
                logger.info('✅ تم إعادة الاتصال بنجاح')
                return True
            
            if attempt < self.max_retries:
                logger.info(f'⏳ الانتظار {self.retry_delay} ثانية قبل المحاولة التالية...')
                time.sleep(self.retry_delay)
        
        logger.error('❌ فشلت جميع محاولات إعادة الاتصال')
        return False
    
    def get_account_balance(self) -> Optional[Dict]:
        """الحصول على رصيد الحساب"""
        try:
            response = self.session.get_wallet_balance(
                accountType='UNIFIED'
            )
            
            if response['retCode'] == 0:
                wallet_data = response['result']['list'][0] if response['result']['list'] else None
                if wallet_data:
                    balance_info = {
                        'total_balance': float(wallet_data.get('totalEquity', 0)),
                        'available_balance': float(wallet_data.get('totalAvailableBalance', 0)),
                        'used_margin': float(wallet_data.get('totalMarginBalance', 0)),
                        'unrealized_pnl': float(wallet_data.get('totalPerpUPL', 0))
                    }
                    logger.info(f'💰 رصيد الحساب: {balance_info["total_balance"]} USDT')
                    return balance_info
            else:
                logger.error(f'❌ خطأ في جلب الرصيد: {response}')
                return None
                
        except Exception as e:
            logger.error(f'❌ خطأ في جلب رصيد الحساب: {e}')
            return None
    
    def get_klines(self, symbol: str, interval: str, limit: int = 100) -> Optional[List[Dict]]:
        """جلب بيانات الشموع (OHLCV)"""
        try:
            response = self.session.get_kline(
                category='spot',
                symbol=symbol,
                interval=interval,
                limit=limit
            )
            
            if response['retCode'] == 0:
                klines = response['result']['list']
                
                # تحويل البيانات إلى صيغة قابلة للاستخدام
                formatted_klines = []
                for kline in reversed(klines):  # ترتيب من القديم إلى الجديد
                    formatted_klines.append({
                        'timestamp': int(kline[0]),
                        'open': float(kline[1]),
                        'high': float(kline[2]),
                        'low': float(kline[3]),
                        'close': float(kline[4]),
                        'volume': float(kline[5])
                    })
                
                logger.info(f'📊 تم جلب {len(formatted_klines)} شمعة لـ {symbol}')
                return formatted_klines
            else:
                logger.error(f'❌ خطأ في جلب البيانات: {response}')
                return None
                
        except Exception as e:
            logger.error(f'❌ خطأ في جلب Klines: {e}')
            return None
    
    def get_ticker(self, symbol: str) -> Optional[Dict]:
        """الحصول على السعر الحالي للعملة"""
        try:
            response = self.session.get_tickers(
                category='spot',
                symbol=symbol
            )
            
            if response['retCode'] == 0 and response['result']['list']:
                ticker = response['result']['list'][0]
                ticker_info = {
                    'symbol': ticker['symbol'],
                    'last_price': float(ticker['lastPrice']),
                    'bid_price': float(ticker['bid1Price']),
                    'ask_price': float(ticker['ask1Price']),
                    'volume_24h': float(ticker['volume24h']),
                    'price_change_24h': float(ticker['price24hPcnt']) * 100
                }
                return ticker_info
            else:
                logger.error(f'❌ خطأ في جلب Ticker: {response}')
                return None
                
        except Exception as e:
            logger.error(f'❌ خطأ في جلب السعر: {e}')
            return None
    
    def get_available_symbols(self) -> List[str]:
        """الحصول على قائمة العملات المتاحة للتداول الفوري"""
        try:
            response = self.session.get_instruments_info(
                category='spot'
            )
            
            if response['retCode'] == 0:
                symbols = [item['symbol'] for item in response['result']['list']]
                logger.info(f'📋 العملات المتاحة: {len(symbols)} عملة')
                return symbols
            else:
                logger.error(f'❌ خطأ في جلب العملات: {response}')
                return []
                
        except Exception as e:
            logger.error(f'❌ خطأ في جلب العملات المتاحة: {e}')
            return []
    
    def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict]:
        """الحصول على الأوامر المفتوحة"""
        try:
            params = {'category': 'spot'}
            if symbol:
                params['symbol'] = symbol
            
            response = self.session.get_open_orders(**params)
            
            if response['retCode'] == 0:
                orders = response['result']['list']
                logger.info(f'📋 الأوامر المفتوحة: {len(orders)}')
                return orders
            else:
                logger.error(f'❌ خطأ في جلب الأوامر: {response}')
                return []
                
        except Exception as e:
            logger.error(f'❌ خطأ في جلب الأوامر المفتوحة: {e}')
            return []
    
    def disconnect(self):
        """قطع الاتصال"""
        self.is_connected = False
        self.session = None
        logger.info('🔌 تم قطع الاتصال من Bybit')

# اختبار الوحدة
if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    
    conn = BybitConnection()
    if conn.connect():
        print('\n✅ الاتصال ناجح!')
        
        # اختبار جلب الرصيد
        balance = conn.get_account_balance()
        if balance:
            print(f'💰 الرصيد: {balance}')
        
        # اختبار جلب البيانات
        klines = conn.get_klines('BTCUSDT', '15', 10)
        if klines:
            print(f'📊 تم جلب {len(klines)} شمعة')
        
        conn.disconnect()
    else:
        print('\n❌ فشل الاتصال!')