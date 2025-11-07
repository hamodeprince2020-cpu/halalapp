"""وحدة إدارة المخاطر ورأس المال"""
import logging
from typing import Dict, Optional, Tuple
import config

logger = logging.getLogger(__name__)

class RiskManager:
    """إدارة المخاطر وحساب أحجام الصفقات"""
    
    def __init__(self):
        """تهيئة مدير المخاطر"""
        self.risk_per_trade = config.RISK_PER_TRADE
        self.stop_loss_pct = config.STOP_LOSS_PERCENTAGE
        self.take_profit_pct = config.TAKE_PROFIT_PERCENTAGE
        self.min_trade_amount = config.MINIMUM_TRADE_AMOUNT
        self.max_open_positions = config.MAX_OPEN_POSITIONS
        
        logger.info('🛡️ تم تهيئة مدير المخاطر')
    
    def calculate_position_size(self, account_balance: float, entry_price: float) -> Optional[float]:
        """حساب حجم الصفقة بناءً على نسبة المخاطرة"""
        try:
            risk_amount = account_balance * self.risk_per_trade
            position_size_usd = risk_amount / self.stop_loss_pct
            
            if position_size_usd < self.min_trade_amount:
                logger.warning(f'⚠️ حجم الصفقة ${position_size_usd:.2f} أقل من الحد الأدنى ${self.min_trade_amount}')
                return None
            
            quantity = position_size_usd / entry_price
            logger.info(f'📊 حجم الصفقة: ${position_size_usd:.2f} ({quantity:.6f} وحدة)')
            return quantity
            
        except Exception as e:
            logger.error(f'❌ خطأ في حساب حجم الصفقة: {e}')
            return None
    
    def calculate_stop_loss(self, entry_price: float, side: str = 'BUY') -> float:
        """حساب سعر وقف الخسارة"""
        if side == 'BUY':
            stop_loss = entry_price * (1 - self.stop_loss_pct)
        else:
            stop_loss = entry_price * (1 + self.stop_loss_pct)
        return round(stop_loss, 2)
    
    def calculate_take_profit(self, entry_price: float, side: str = 'BUY') -> float:
        """حساب سعر جني الأرباح"""
        if side == 'BUY':
            take_profit = entry_price * (1 + self.take_profit_pct)
        else:
            take_profit = entry_price * (1 - self.take_profit_pct)
        return round(take_profit, 2)
    
    def calculate_profit_loss(self, entry_price: float, exit_price: float, 
                             quantity: float, side: str = 'BUY') -> Tuple[float, float]:
        """حساب الربح/الخسارة"""
        if side == 'BUY':
            profit_loss = (exit_price - entry_price) * quantity
        else:
            profit_loss = (entry_price - exit_price) * quantity
        
        profit_loss_pct = (profit_loss / (entry_price * quantity)) * 100
        return round(profit_loss, 2), round(profit_loss_pct, 2)
    
    def validate_trade(self, account_balance: float, position_size_usd: float, 
                      open_positions: int) -> Tuple[bool, str]:
        """التحقق النهائي قبل فتح صفقة"""
        if position_size_usd > account_balance:
            return False, f'رصيد غير كافي (${account_balance:.2f} < ${position_size_usd:.2f})'
        
        if position_size_usd < self.min_trade_amount:
            return False, f'حجم الصفقة أقل من الحد الأدنى (${position_size_usd:.2f} < ${self.min_trade_amount})'
        
        if open_positions >= self.max_open_positions:
            return False, f'تم الوصول للحد الأقصى للصفقات المفتوحة ({open_positions}/{self.max_open_positions})'
        
        return True, 'جميع الشروط مستوفاة'
    
    def get_trade_plan(self, entry_price: float, account_balance: float, 
                      side: str = 'BUY') -> Optional[Dict]:
        """إنشاء خطة تداول كاملة"""
        try:
            quantity = self.calculate_position_size(account_balance, entry_price)
            if not quantity:
                return None
            
            stop_loss = self.calculate_stop_loss(entry_price, side)
            take_profit = self.calculate_take_profit(entry_price, side)
            position_size_usd = quantity * entry_price
            
            expected_loss, loss_pct = self.calculate_profit_loss(entry_price, stop_loss, quantity, side)
            expected_profit, profit_pct = self.calculate_profit_loss(entry_price, take_profit, quantity, side)
            
            trade_plan = {
                'entry_price': entry_price,
                'quantity': round(quantity, 6),
                'position_size_usd': round(position_size_usd, 2),
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'expected_loss': expected_loss,
                'expected_profit': expected_profit,
                'risk_reward_ratio': round(abs(expected_profit / expected_loss), 2) if expected_loss != 0 else 0,
                'side': side
            }
            
            logger.info('\n' + '='*60)
            logger.info('📄 خطة التداول')
            logger.info('='*60)
            logger.info(f'💵 سعر الدخول: ${entry_price}')
            logger.info(f'📊 الكمية: {quantity:.6f} ({position_size_usd:.2f} USD)')
            logger.info(f'🛑 Stop Loss: ${stop_loss} (خسارة متوقعة: ${expected_loss})')
            logger.info(f'🎯 Take Profit: ${take_profit} (ربح متوقع: ${expected_profit})')
            logger.info(f'📈 نسبة المخاطرة/العائد: 1:{trade_plan["risk_reward_ratio"]}')
            logger.info('='*60 + '\n')
            
            return trade_plan
            
        except Exception as e:
            logger.error(f'❌ خطأ في إنشاء خطة التداول: {e}')
            return None
    
    def check_stop_loss(self, entry_price: float, current_price: float, 
                       stop_loss: float, side: str = 'BUY') -> bool:
        """التحقق من الوصول لوقف الخسارة"""
        if side == 'BUY':
            return current_price <= stop_loss
        else:
            return current_price >= stop_loss
    
    def check_take_profit(self, entry_price: float, current_price: float, 
                         take_profit: float, side: str = 'BUY') -> bool:
        """التحقق من الوصول لجني الأرباح"""
        if side == 'BUY':
            return current_price >= take_profit
        else:
            return current_price <= take_profit

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    print('✅ وحدة إدارة المخاطر جاهزة!')
