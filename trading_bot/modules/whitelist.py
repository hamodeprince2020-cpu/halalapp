"""وحدة فلترة الأصول وإدارة القائمة البيضاء"""
import logging
from typing import List, Set
import config

logger = logging.getLogger(__name__)

class WhitelistManager:
    """إدارة القائمة البيضاء للعملات المعتمدة شرعاً"""
    
    def __init__(self, connection):
        """تهيئة مدير القائمة البيضاء"""
        self.connection = connection
        self.whitelist: Set[str] = set(config.WHITELIST_SYMBOLS)
        self.available_symbols: Set[str] = set()
        self.valid_symbols: Set[str] = set()
        
        logger.info(f'🔍 تهيئة القائمة البيضاء: {len(self.whitelist)} عملة')
    
    def validate_whitelist(self) -> bool:
        """التحقق من توافر العملات في القائمة البيضاء على Bybit"""
        try:
            logger.info('🔍 التحقق من توافر العملات في القائمة البيضاء...')
            
            # جلب جميع العملات المتاحة على Bybit
            self.available_symbols = set(self.connection.get_available_symbols())
            
            if not self.available_symbols:
                logger.error('❌ لم يتم جلب أي عملات من Bybit')
                return False
            
            # التحقق من كل عملة في القائمة البيضاء
            self.valid_symbols = self.whitelist.intersection(self.available_symbols)
            invalid_symbols = self.whitelist - self.available_symbols
            
            # عرض النتائج
            if self.valid_symbols:
                logger.info(f'✅ العملات الصالحة ({len(self.valid_symbols)}): {", ".join(self.valid_symbols)}')
            
            if invalid_symbols:
                logger.warning(f'⚠️ عملات غير متاحة ({len(invalid_symbols)}): {", ".join(invalid_symbols)}')
            
            if not self.valid_symbols:
                logger.error('❌ لا توجد عملات صالحة للتداول!')
                return False
            
            logger.info(f'✅ التحقق اكتمل: {len(self.valid_symbols)} عملة متاحة للتداول')
            return True
            
        except Exception as e:
            logger.error(f'❌ خطأ في التحقق من القائمة البيضاء: {e}')
            return False
    
    def is_allowed(self, symbol: str) -> bool:
        """التحقق من أن العملة مسموح بها"""
        is_valid = symbol in self.valid_symbols
        
        if not is_valid:
            logger.warning(f'⚠️ العملة {symbol} غير مسموح بها أو غير متاحة')
        
        return is_valid
    
    def filter_symbols(self, symbols: List[str]) -> List[str]:
        """فلترة قائمة من العملات والاحتفاظ بالمسموح بها فقط"""
        filtered = [s for s in symbols if self.is_allowed(s)]
        
        if len(filtered) < len(symbols):
            removed = len(symbols) - len(filtered)
            logger.info(f'🔍 تمت فلترة {removed} عملة غير مسموح بها')
        
        return filtered
    
    def get_valid_symbols(self) -> List[str]:
        """الحصول على قائمة العملات الصالحة"""
        return list(self.valid_symbols)
    
    def add_to_whitelist(self, symbol: str) -> bool:
        """إضافة عملة إلى القائمة البيضاء"""
        if symbol in self.available_symbols:
            self.whitelist.add(symbol)
            self.valid_symbols.add(symbol)
            logger.info(f'✅ تمت إضافة {symbol} إلى القائمة البيضاء')
            return True
        else:
            logger.error(f'❌ العملة {symbol} غير متاحة على Bybit')
            return False
    
    def remove_from_whitelist(self, symbol: str) -> bool:
        """إزالة عملة من القائمة البيضاء"""
        if symbol in self.whitelist:
            self.whitelist.remove(symbol)
            self.valid_symbols.discard(symbol)
            logger.info(f'✅ تمت إزالة {symbol} من القائمة البيضاء')
            return True
        else:
            logger.warning(f'⚠️ العملة {symbol} غير موجودة في القائمة البيضاء')
            return False
    
    def get_whitelist_info(self) -> dict:
        """الحصول على معلومات القائمة البيضاء"""
        return {
            'total_whitelist': len(self.whitelist),
            'valid_symbols': len(self.valid_symbols),
            'invalid_symbols': len(self.whitelist - self.valid_symbols),
            'whitelist': list(self.whitelist),
            'valid': list(self.valid_symbols),
            'invalid': list(self.whitelist - self.valid_symbols)
        }
    
    def print_status(self):
        """عرض حالة القائمة البيضاء"""
        info = self.get_whitelist_info()
        
        print('\n' + '='*60)
        print('📋 حالة القائمة البيضاء')
        print('='*60)
        print(f'إجمالي العملات في القائمة: {info["total_whitelist"]}')
        print(f'العملات الصالحة للتداول: {info["valid_symbols"]}')
        print(f'العملات غير المتاحة: {info["invalid_symbols"]}')
        
        if info['valid']:
            print(f'\n✅ العملات الصالحة:')
            for symbol in info['valid']:
                print(f'  • {symbol}')
        
        if info['invalid']:
            print(f'\n❌ العملات غير المتاحة:')
            for symbol in info['invalid']:
                print(f'  • {symbol}')
        
        print('='*60 + '\n')

# اختبار الوحدة
if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    
    from connection import BybitConnection
    
    conn = BybitConnection()
    if conn.connect():
        whitelist_manager = WhitelistManager(conn)
        
        if whitelist_manager.validate_whitelist():
            whitelist_manager.print_status()
            
            # اختبار الفلترة
            test_symbols = ['BTCUSDT', 'ETHUSDT', 'XRPUSDT', 'INVALID']
            filtered = whitelist_manager.filter_symbols(test_symbols)
            print(f'\n🔍 اختبار الفلترة:')
            print(f'قبل: {test_symbols}')
            print(f'بعد: {filtered}')
        
        conn.disconnect()
    else:
        print('❌ فشل الاتصال!')