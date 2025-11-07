"""وحدة التسجيل والتقارير"""
import logging
import os
from datetime import datetime, date
from typing import Dict
import config

logger = logging.getLogger(__name__)

class TradingLogger:
    """إدارة تسجيل الأحداث وإنشاء التقارير"""
    
    def __init__(self, database):
        """تهيئة نظام التسجيل"""
        self.database = database
        self.setup_logging()
        
        logger.info('📝 تم تهيئة نظام التسجيل')
    
    def setup_logging(self):
        """إعداد نظام التسجيل"""
        try:
            # إنشاء مجلد logs إذا لم يكن موجوداً
            log_dir = os.path.dirname(config.LOG_FILE_PATH)
            if log_dir and not os.path.exists(log_dir):
                os.makedirs(log_dir)
            
            # إعداد التسجيل
            logging.basicConfig(
                level=getattr(logging, config.LOG_LEVEL),
                format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                handlers=[
                    logging.FileHandler(config.LOG_FILE_PATH, encoding='utf-8'),
                    logging.StreamHandler()
                ]
            )
            
        except Exception as e:
            print(f'❌ خطأ في إعداد التسجيل: {e}')
    
    def log_decision(self, symbol: str, signal: str, analysis: Dict):
        """تسجيل قرار تداول"""
        try:
            signal_data = {
                'symbol': symbol,
                'signal': signal,
                'price': analysis.get('price', 0),
                'rsi': analysis.get('rsi'),
                'ema_fast': analysis.get('ema_fast'),
                'ema_slow': analysis.get('ema_slow'),
                'macd': analysis.get('macd'),
                'macd_signal': analysis.get('macd_signal'),
                'volume': analysis.get('volume'),
                'analysis_data': analysis,
                'timestamp': datetime.now().isoformat()
            }
            
            self.database.save_signal(signal_data)
            logger.info(f'📊 قرار {symbol}: {signal}')
            
        except Exception as e:
            logger.error(f'❌ خطأ في تسجيل القرار: {e}')
    
    def log_trade(self, trade_id: str, action: str, details: str = ''):
        """تسجيل حدث صفقة"""
        logger.info(f'💼 {action}: {trade_id}')
        if details:
            logger.info(f'   📝 {details}')
    
    def log_error(self, error_type: str, error_message: str, context: str = ''):
        """تسجيل خطأ"""
        try:
            import traceback
            stack_trace = traceback.format_exc()
            
            self.database.log_error(
                error_type=error_type,
                error_message=error_message,
                stack_trace=stack_trace,
                context=context
            )
            
            logger.error(f'❌ {error_type}: {error_message}')
            
        except Exception as e:
            logger.error(f'❌ خطأ في تسجيل الخطأ: {e}')
    
    def generate_daily_report(self) -> Dict:
        """إنشاء تقرير يومي"""
        try:
            stats = self.database.get_statistics()
            
            today = date.today().isoformat()
            self.database.update_daily_stats(today, {
                'total_trades': stats.get('total_trades', 0),
                'winning_trades': stats.get('winning_trades', 0),
                'losing_trades': stats.get('losing_trades', 0),
                'total_profit_loss': stats.get('total_profit_loss', 0),
                'win_rate': stats.get('win_rate', 0),
                'account_balance': 0  # سيتم تحديثه من الاتصال
            })
            
            logger.info('\n' + '='*60)
            logger.info('📊 تقرير يومي')
            logger.info('='*60)
            logger.info(f'إجمالي الصفقات: {stats.get("total_trades", 0)}')
            logger.info(f'الصفقات المغلقة: {stats.get("closed_trades", 0)}')
            logger.info(f'الصفقات المفتوحة: {stats.get("open_trades", 0)}')
            logger.info(f'الصفقات الرابحة: {stats.get("winning_trades", 0)}')
            logger.info(f'الصفقات الخاسرة: {stats.get("losing_trades", 0)}')
            logger.info(f'نسبة النجاح: {stats.get("win_rate", 0):.2f}%')
            logger.info(f'إجمالي الربح/الخسارة: ${stats.get("total_profit_loss", 0):.2f}')
            logger.info('='*60 + '\n')
            
            return stats
            
        except Exception as e:
            logger.error(f'❌ خطأ في إنشاء التقرير اليومي: {e}')
            return {}
    
    def send_notification(self, message: str, notification_type: str = 'INFO'):
        """إرسال إشعار (Telegram/Email)"""
        try:
            # إشعارات Telegram
            if config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID:
                # TODO: تنفيذ إرسال Telegram
                logger.info(f'📱 [Telegram] {message}')
            
            # إشعارات البريد الإلكتروني
            if config.EMAIL_ENABLED:
                # TODO: تنفيذ إرسال البريد
                logger.info(f'📧 [Email] {message}')
            
        except Exception as e:
            logger.error(f'❌ خطأ في إرسال الإشعار: {e}')

# اختبار الوحدة
if __name__ == '__main__':
    from database import TradingDatabase
    
    db = TradingDatabase('test_trading_bot.db')
    trading_logger = TradingLogger(db)
    
    # اختبار التسجيل
    trading_logger.log_decision('BTCUSDT', 'BUY', {
        'price': 50000,
        'rsi': 28,
        'ema_fast': 49800,
        'ema_slow': 49500
    })
    
    # اختبار التقرير
    report = trading_logger.generate_daily_report()
    print('✅ تم اختبار نظام التسجيل بنجاح!')
