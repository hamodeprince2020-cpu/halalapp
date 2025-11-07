"""
Halal Trading Bot - روبوت التداول الحلال
البرنامج الرئيسي للبوت
"""
import logging
import time
import sys
from datetime import datetime
from typing import Dict
import config
from database import TradingDatabase
from modules import (
    BybitConnection,
    WhitelistManager,
    TechnicalAnalyzer,
    RiskManager,
    OrderExecutor,
    TradingLogger
)

# إعداد التسجيل
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class HalalTradingBot:
    """روبوت التداول الحلال الرئيسي"""
    
    def __init__(self):
        """تهيئة البوت"""
        logger.info('\n' + '='*70)
        logger.info('🤖 بدء تشغيل روبوت التداول الحلال (Halal Trading Bot)')
        logger.info('='*70)
        
        # عرض الإعدادات
        config.print_config()
        
        # التحقق من الإعدادات
        errors = config.validate_config()
        if errors:
            logger.error('\n❌ أخطاء في الإعدادات:')
            for error in errors:
                logger.error(f'  {error}')
            sys.exit(1)
        
        # تهيئة المكونات
        self.database = TradingDatabase(config.DATABASE_PATH)
        self.connection = None
        self.whitelist_manager = None
        self.analyzer = TechnicalAnalyzer()
        self.risk_manager = RiskManager()
        self.executor = None
        self.logger = TradingLogger(self.database)
        
        self.running = False
        
        logger.info('✅ تم تهيئة جميع المكونات\n')
    
    def initialize_connection(self) -> bool:
        """إنشاء الاتصال مع Bybit"""
        try:
            logger.info('🔌 إنشاء الاتصال مع Bybit...')
            
            self.connection = BybitConnection()
            
            if not self.connection.connect():
                logger.error('❌ فشل الاتصال بـ Bybit')
                return False
            
            # التحقق من القائمة البيضاء
            self.whitelist_manager = WhitelistManager(self.connection)
            if not self.whitelist_manager.validate_whitelist():
                logger.error('❌ فشل التحقق من القائمة البيضاء')
                return False
            
            # تهيئة منفذ الأوامر
            self.executor = OrderExecutor(self.connection, self.database)
            
            logger.info('✅ تم الاتصال بنجاح\n')
            return True
            
        except Exception as e:
            logger.error(f'❌ خطأ في تهيئة الاتصال: {e}')
            return False
    
    def analyze_symbol(self, symbol: str):
        """تحليل عملة واحدة"""
        try:
            logger.info(f'\n📊 تحليل {symbol}...')
            
            # جلب البيانات
            klines = self.connection.get_klines(
                symbol=symbol,
                interval=config.TIMEFRAME,
                limit=config.CANDLES_LIMIT
            )
            
            if not klines:
                logger.warning(f'⚠️ لم يتم جلب بيانات {symbol}')
                return
            
            # التحليل الفني
            analysis = self.analyzer.analyze(klines)
            if not analysis:
                logger.warning(f'⚠️ فشل تحليل {symbol}')
                return
            
            # إنشاء الإشارة
            signal = self.analyzer.generate_signal(analysis)
            
            # تسجيل القرار
            self.logger.log_decision(symbol, signal, analysis)
            
            # التحقق من إشارة الشراء
            if signal == 'BUY':
                self.process_buy_signal(symbol, analysis)
            
        except Exception as e:
            logger.error(f'❌ خطأ في تحليل {symbol}: {e}')
            self.logger.log_error('Analysis Error', str(e), f'Symbol: {symbol}')
    
    def process_buy_signal(self, symbol: str, analysis: Dict):
        """معالجة إشارة شراء"""
        try:
            logger.info(f'\n🎯 إشارة شراء لـ {symbol}!')
            
            # جلب رصيد الحساب
            balance_info = self.connection.get_account_balance()
            if not balance_info:
                logger.error('❌ فشل جلب رصيد الحساب')
                return
            
            account_balance = balance_info['available_balance']
            logger.info(f'💰 الرصيد المتاح: ${account_balance:.2f}')
            
            # إنشاء خطة التداول
            entry_price = analysis['price']
            trade_plan = self.risk_manager.get_trade_plan(
                entry_price=entry_price,
                account_balance=account_balance,
                side='BUY'
            )
            
            if not trade_plan:
                logger.warning('⚠️ فشل إنشاء خطة التداول')
                return
            
            # التحقق النهائي
            open_trades = len(self.database.get_open_trades())
            is_valid, message = self.risk_manager.validate_trade(
                account_balance=account_balance,
                position_size_usd=trade_plan['position_size_usd'],
                open_positions=open_trades
            )
            
            if not is_valid:
                logger.warning(f'⚠️ لم يتم فتح الصفقة: {message}')
                return
            
            # فتح الصفقة
            trade_id = self.executor.open_trade(symbol, trade_plan, analysis)
            
            if trade_id:
                logger.info(f'✅ تم فتح الصفقة بنجاح: {trade_id}')
                self.logger.log_trade(trade_id, 'فتح صفقة', f'{symbol} @ ${entry_price}')
                
                # إرسال إشعار
                self.logger.send_notification(
                    f'🟢 صفقة جديدة: {symbol} @ ${entry_price}',
                    'TRADE_OPEN'
                )
            else:
                logger.error('❌ فشل فتح الصفقة')
            
        except Exception as e:
            logger.error(f'❌ خطأ في معالجة إشارة الشراء: {e}')
            self.logger.log_error('Buy Signal Error', str(e), f'Symbol: {symbol}')
    
    def trading_cycle(self):
        """دورة تداول واحدة"""
        try:
            logger.info('\n' + '='*70)
            logger.info(f'🔄 دورة تداول جديدة - {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
            logger.info('='*70)
            
            # مراقبة الصفقات المفتوحة
            closed_count = self.executor.monitor_open_trades(self.risk_manager)
            if closed_count > 0:
                logger.info(f'✅ تم إغلاق {closed_count} صفقة')
            
            # الحصول على العملات الصالحة
            valid_symbols = self.whitelist_manager.get_valid_symbols()
            logger.info(f'\n📋 تحليل {len(valid_symbols)} عملة...')
            
            # تحليل كل عملة
            for symbol in valid_symbols:
                self.analyze_symbol(symbol)
                time.sleep(2)  # تأخير بسيط بين العملات
            
            logger.info('\n✅ اكتملت دورة التداول')
            
        except Exception as e:
            logger.error(f'❌ خطأ في دورة التداول: {e}')
            self.logger.log_error('Trading Cycle Error', str(e))
    
    def start(self):
        """بدء تشغيل البوت"""
        try:
            # الاتصال
            if not self.initialize_connection():
                logger.error('❌ فشل بدء البوت')
                return
            
            self.running = True
            logger.info('🚀 بدأ البوت في العمل...\n')
            
            cycle_count = 0
            
            # الحلقة الرئيسية
            while self.running:
                try:
                    cycle_count += 1
                    self.trading_cycle()
                    
                    # تقرير يومي كل 24 ساعة
                    if cycle_count % 24 == 0:
                        self.logger.generate_daily_report()
                    
                    # الانتظار قبل الدورة التالية
                    logger.info(f'\n⏳ الانتظار {config.UPDATE_INTERVAL} ثانية...\n')
                    time.sleep(config.UPDATE_INTERVAL)
                    
                except KeyboardInterrupt:
                    logger.info('\n\n⚠️ تم إيقاف البوت بواسطة المستخدم')
                    break
                except Exception as e:
                    logger.error(f'❌ خطأ في الحلقة الرئيسية: {e}')
                    self.logger.log_error('Main Loop Error', str(e))
                    time.sleep(60)
            
        except Exception as e:
            logger.error(f'❌ خطأ فادح: {e}')
            self.logger.log_error('Fatal Error', str(e))
        finally:
            self.stop()
    
    def stop(self):
        """إيقاف البوت"""
        logger.info('\n🛑 إيقاف البوت...')
        
        self.running = False
        
        # قطع الاتصال
        if self.connection:
            self.connection.disconnect()
        
        # تقرير نهائي
        self.logger.generate_daily_report()
        
        logger.info('✅ تم إيقاف البوت بنجاح')
        logger.info('='*70 + '\n')

def main():
    """النقطة الرئيسية للتشغيل"""
    try:
        bot = HalalTradingBot()
        bot.start()
    except Exception as e:
        logger.error(f'❌ خطأ في بدء البوت: {e}')
        sys.exit(1)

if __name__ == '__main__':
    main()
