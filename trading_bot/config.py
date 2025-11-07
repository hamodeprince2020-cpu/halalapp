"""ملف الإعدادات - يحتوي على جميع الإعدادات والمفاتيح"""
import os
from typing import List
from dotenv import load_dotenv

load_dotenv()

# ==================== إعدادات Bybit API ====================
# للحصول على المفاتيح: قم بزيارة https://www.bybit.com/app/user/api-management
BYBIT_API_KEY = os.getenv('BYBIT_API_KEY', 'YOUR_API_KEY_HERE')
BYBIT_API_SECRET = os.getenv('BYBIT_API_SECRET', 'YOUR_API_SECRET_HERE')

# استخدام Testnet للاختبار (True) أو الحساب الحقيقي (False)
USE_TESTNET = os.getenv('USE_TESTNET', 'True').lower() == 'true'

# عنوان API
BYBIT_MAINNET_URL = 'https://api.bybit.com'
BYBIT_TESTNET_URL = 'https://api-testnet.bybit.com'

# ==================== القائمة البيضاء للعملات المعتمدة شرعاً ====================
# العملات المسموح بها للتداول فقط
WHITELIST_SYMBOLS: List[str] = [
    'BTCUSDT',   # Bitcoin
    'ETHUSDT',   # Ethereum
    'BNBUSDT',   # Binance Coin
    'SOLUSDT',   # Solana
    'ADAUSDT',   # Cardano
]

# ==================== إعدادات استراتيجية التداول ====================
# الفترة الزمنية للشموع (1, 5, 15, 30, 60, 240, D)
TIMEFRAME = os.getenv('TIMEFRAME', '15')  # 15 دقيقة

# عدد الشموع للتحليل
CANDLES_LIMIT = int(os.getenv('CANDLES_LIMIT', '100'))

# معايير مؤشر RSI
RSI_PERIOD = int(os.getenv('RSI_PERIOD', '14'))
RSI_OVERSOLD = int(os.getenv('RSI_OVERSOLD', '30'))  # إشارة شراء
RSI_OVERBOUGHT = int(os.getenv('RSI_OVERBOUGHT', '70'))  # إشارة بيع

# معايير المتوسطات المتحركة (EMA)
EMA_FAST = int(os.getenv('EMA_FAST', '12'))  # المتوسط السريع
EMA_SLOW = int(os.getenv('EMA_SLOW', '26'))  # المتوسط البطيء

# معايير MACD
MACD_FAST = int(os.getenv('MACD_FAST', '12'))
MACD_SLOW = int(os.getenv('MACD_SLOW', '26'))
MACD_SIGNAL = int(os.getenv('MACD_SIGNAL', '9'))

# ==================== إدارة المخاطر ====================
# نسبة رأس المال المخاطر به في كل صفقة (2% = 0.02)
RISK_PER_TRADE = float(os.getenv('RISK_PER_TRADE', '0.02'))  # 2%

# نسبة وقف الخسارة من سعر الدخول
STOP_LOSS_PERCENTAGE = float(os.getenv('STOP_LOSS_PERCENTAGE', '0.02'))  # 2%

# نسبة جني الأرباح من سعر الدخول
TAKE_PROFIT_PERCENTAGE = float(os.getenv('TAKE_PROFIT_PERCENTAGE', '0.04'))  # 4%

# نسبة المخاطرة إلى العائد
RISK_REWARD_RATIO = TAKE_PROFIT_PERCENTAGE / STOP_LOSS_PERCENTAGE  # 2:1

# الحد الأدنى للصفقة بالدولار
MINIMUM_TRADE_AMOUNT = float(os.getenv('MINIMUM_TRADE_AMOUNT', '10.0'))

# الحد الأقصى للصفقات المفتوحة في نفس الوقت
MAX_OPEN_POSITIONS = int(os.getenv('MAX_OPEN_POSITIONS', '3'))

# ==================== إعدادات التنفيذ ====================
# نوع الأمر (MARKET أو LIMIT)
ORDER_TYPE = os.getenv('ORDER_TYPE', 'LIMIT')

# فترة الانتظار لتنفيذ أمر LIMIT (بالثواني)
LIMIT_ORDER_TIMEOUT = int(os.getenv('LIMIT_ORDER_TIMEOUT', '60'))

# مدى السعر المقبول لأمر LIMIT (0.1% = 0.001)
LIMIT_PRICE_OFFSET = float(os.getenv('LIMIT_PRICE_OFFSET', '0.001'))

# ==================== إعدادات التسجيل ====================
# مستوى التسجيل (DEBUG, INFO, WARNING, ERROR)
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')

# مسار ملف السجل
LOG_FILE_PATH = os.getenv('LOG_FILE_PATH', 'logs/trading_bot.log')

# الاحتفاظ بسجلات كم يوم
LOG_RETENTION_DAYS = int(os.getenv('LOG_RETENTION_DAYS', '30'))

# ==================== إعدادات قاعدة البيانات ====================
DATABASE_PATH = os.getenv('DATABASE_PATH', 'trading_bot.db')

# ==================== إعدادات الإشعارات ====================
# إشعارات Telegram (اختياري)
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', '')

# إشعارات البريد الإلكتروني (اختياري)
EMAIL_ENABLED = os.getenv('EMAIL_ENABLED', 'False').lower() == 'true'
EMAIL_SENDER = os.getenv('EMAIL_SENDER', '')
EMAIL_RECEIVER = os.getenv('EMAIL_RECEIVER', '')
EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD', '')
SMTP_SERVER = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))

# ==================== إعدادات عامة ====================
# فترة التحديث (بالثواني) - كم مرة يفحص البوت السوق
UPDATE_INTERVAL = int(os.getenv('UPDATE_INTERVAL', '60'))  # دقيقة واحدة

# وضع التشغيل
DRY_RUN = os.getenv('DRY_RUN', 'True').lower() == 'true'  # وضع المحاكاة

# الرافعة المالية (يجب أن تكون 1 للحساب الإسلامي)
LEVERAGE = 1  # ممنوع استخدام الرافعة المالية

# ==================== التحقق من الإعدادات ====================
def validate_config():
    """التحقق من صحة الإعدادات"""
    errors = []
    
    if not USE_TESTNET and (BYBIT_API_KEY == 'YOUR_API_KEY_HERE' or BYBIT_API_SECRET == 'YOUR_API_SECRET_HERE'):
        errors.append('⚠️ يجب تعيين مفاتيح Bybit API في ملف .env')
    
    if not WHITELIST_SYMBOLS:
        errors.append('⚠️ القائمة البيضاء فارغة! يجب تحديد عملات للتداول')
    
    if RISK_PER_TRADE <= 0 or RISK_PER_TRADE > 0.1:
        errors.append('⚠️ نسبة المخاطرة يجب أن تكون بين 0 و 10%')
    
    if LEVERAGE != 1:
        errors.append('⚠️ الرافعة المالية يجب أن تكون 1:1 (بدون رافعة) للحساب الإسلامي')
    
    return errors

# ==================== عرض الإعدادات ====================
def print_config():
    """عرض الإعدادات الحالية"""
    print('\n' + '='*60)
    print('⚙️  إعدادات روبوت التداول الحلال')
    print('='*60)
    print(f'🔐 وضع الاختبار: {"نعم" if USE_TESTNET else "لا (حساب حقيقي)"}')
    print(f'🔐 وضع المحاكاة (DRY_RUN): {"نعم" if DRY_RUN else "لا"}')
    print(f'📊 القائمة البيضاء: {", ".join(WHITELIST_SYMBOLS)}')
    print(f'⏰ الفترة الزمنية: {TIMEFRAME} دقيقة')
    print(f'📈 RSI: Period={RSI_PERIOD}, Oversold={RSI_OVERSOLD}, Overbought={RSI_OVERBOUGHT}')
    print(f'📈 EMA: Fast={EMA_FAST}, Slow={EMA_SLOW}')
    print(f'💰 المخاطرة لكل صفقة: {RISK_PER_TRADE*100}%')
    print(f'🛑 Stop Loss: {STOP_LOSS_PERCENTAGE*100}%')
    print(f'🎯 Take Profit: {TAKE_PROFIT_PERCENTAGE*100}%')
    print(f'📊 نسبة المخاطرة/العائد: 1:{RISK_REWARD_RATIO:.1f}')
    print(f'🔄 تحديث كل: {UPDATE_INTERVAL} ثانية')
    print('='*60 + '\n')

if __name__ == '__main__':
    print_config()
    errors = validate_config()
    if errors:
        print('\n❌ أخطاء في الإعدادات:')
        for error in errors:
            print(f'  {error}')
    else:
        print('✅ جميع الإعدادات صحيحة!')