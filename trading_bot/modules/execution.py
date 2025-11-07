"""وحدة التنفيذ ومراقبة الصفقات"""
import logging
import time
from typing import Dict, Optional
from datetime import datetime
import uuid
import config

logger = logging.getLogger(__name__)

class OrderExecutor:
    """تنفيذ ومراقبة أوامر التداول"""
    
    def __init__(self, connection, database):
        """تهيئة منفذ الأوامر"""
        self.connection = connection
        self.database = database
        self.dry_run = config.DRY_RUN
        self.order_type = config.ORDER_TYPE
        
        mode = '🟡 وضع المحاكاة' if self.dry_run else '🔴 وضع حقيقي'
        logger.info(f'🚀 تم تهيئة منفذ الأوامر ({mode})')
    
    def place_limit_order(self, symbol: str, side: str, quantity: float, price: float) -> Optional[Dict]:
        """وضع أمر Limit"""
        try:
            if self.dry_run:
                logger.info(f'🟡 [محاكاة] أمر {side} Limit: {quantity} {symbol} @ ${price}')
                return {
                    'orderId': f'DRY_{uuid.uuid4().hex[:8]}',
                    'symbol': symbol,
                    'side': side,
                    'orderType': 'Limit',
                    'qty': str(quantity),
                    'price': str(price),
                    'orderStatus': 'Filled',
                    'cumExecQty': str(quantity),
                    'avgPrice': str(price)
                }
            
            response = self.connection.session.place_order(
                category='spot',
                symbol=symbol,
                side='Buy' if side == 'BUY' else 'Sell',
                orderType='Limit',
                qty=str(quantity),
                price=str(price),
                timeInForce='GTC'
            )
            
            if response['retCode'] == 0:
                logger.info(f'✅ تم وضع الأمر: {response["result"]["orderId"]}')
                return response['result']
            else:
                logger.error(f'❌ فشل وضع الأمر: {response}')
                return None
                
        except Exception as e:
            logger.error(f'❌ خطأ في وضع الأمر: {e}')
            return None
    
    def open_trade(self, symbol: str, trade_plan: Dict, analysis: Dict) -> Optional[str]:
        """فتح صفقة جديدة"""
        try:
            logger.info(f'\n🚀 فتح صفقة {symbol}...')
            
            # وضع أمر الدخول
            ticker = self.connection.get_ticker(symbol)
            entry_price = ticker['last_price'] if ticker else trade_plan['entry_price']
            
            order = self.place_limit_order(
                symbol=symbol,
                side=trade_plan['side'],
                quantity=trade_plan['quantity'],
                price=entry_price
            )
            
            if not order:
                logger.error('❌ فشل وضع أمر الدخول')
                return None
            
            trade_id = f'TRADE_{uuid.uuid4().hex[:12]}'
            
            trade_data = {
                'trade_id': trade_id,
                'symbol': symbol,
                'side': trade_plan['side'],
                'type': self.order_type,
                'quantity': trade_plan['quantity'],
                'entry_price': float(order.get('avgPrice', entry_price)),
                'stop_loss': trade_plan['stop_loss'],
                'take_profit': trade_plan['take_profit'],
                'status': 'OPEN',
                'entry_time': datetime.now().isoformat(),
                'strategy_data': {
                    'rsi': analysis.get('rsi'),
                    'ema_fast': analysis.get('ema_fast'),
                    'ema_slow': analysis.get('ema_slow'),
                    'order_id': order.get('orderId')
                }
            }
            
            if self.database.save_trade(trade_data):
                logger.info(f'✅ تم فتح الصفقة: {trade_id}')
                return trade_id
            else:
                logger.error('❌ فشل حفظ الصفقة في قاعدة البيانات')
                return None
                
        except Exception as e:
            logger.error(f'❌ خطأ في فتح الصفقة: {e}')
            return None
    
    def close_trade(self, trade_id: str, exit_price: float, reason: str = '') -> bool:
        """إغلاق صفقة"""
        try:
            trade = self.database.get_trade_by_id(trade_id)
            if not trade:
                logger.error(f'❌ الصفقة {trade_id} غير موجودة')
                return False
            
            entry_price = trade['entry_price']
            quantity = trade['quantity']
            side = trade['side']
            
            if side == 'BUY':
                profit_loss = (exit_price - entry_price) * quantity
            else:
                profit_loss = (entry_price - exit_price) * quantity
            
            profit_loss_pct = (profit_loss / (entry_price * quantity)) * 100
            
            update_data = {
                'exit_price': exit_price,
                'profit_loss': round(profit_loss, 2),
                'profit_loss_percentage': round(profit_loss_pct, 2),
                'status': 'CLOSED',
                'exit_time': datetime.now().isoformat(),
                'notes': reason
            }
            
            if self.database.update_trade(trade_id, update_data):
                emoji = '🟢' if profit_loss > 0 else '🔴'
                logger.info(f'{emoji} تم إغلاق الصفقة {trade_id}')
                logger.info(f'  💵 الربح/الخسارة: ${profit_loss:.2f} ({profit_loss_pct:.2f}%)')
                if reason:
                    logger.info(f'  📝 السبب: {reason}')
                return True
            else:
                return False
                
        except Exception as e:
            logger.error(f'❌ خطأ في إغلاق الصفقة: {e}')
            return False
    
    def monitor_open_trades(self, risk_manager) -> int:
        """مراقبة الصفقات المفتوحة"""
        try:
            open_trades = self.database.get_open_trades()
            closed_count = 0
            
            if not open_trades:
                return 0
            
            logger.info(f'\n🔍 مراقبة {len(open_trades)} صفقة مفتوحة...')
            
            for trade in open_trades:
                symbol = trade['symbol']
                trade_id = trade['trade_id']
                
                ticker = self.connection.get_ticker(symbol)
                if not ticker:
                    continue
                
                current_price = ticker['last_price']
                entry_price = trade['entry_price']
                stop_loss = trade['stop_loss']
                take_profit = trade['take_profit']
                side = trade['side']
                
                if risk_manager.check_stop_loss(entry_price, current_price, stop_loss, side):
                    self.close_trade(trade_id, current_price, 'وصل لـ Stop Loss')
                    closed_count += 1
                    continue
                
                if risk_manager.check_take_profit(entry_price, current_price, take_profit, side):
                    self.close_trade(trade_id, current_price, 'وصل لـ Take Profit')
                    closed_count += 1
                    continue
                
                profit_loss, pl_pct = risk_manager.calculate_profit_loss(
                    entry_price, current_price, trade['quantity'], side
                )
                emoji = '🟢' if profit_loss > 0 else '🔴'
                logger.info(f'{emoji} {symbol}: ${profit_loss:.2f} ({pl_pct:.2f}%) | السعر: ${current_price}')
            
            return closed_count
            
        except Exception as e:
            logger.error(f'❌ خطأ في مراقبة الصفقات: {e}')
            return 0

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    print('✅ وحدة التنفيذ جاهزة!')
