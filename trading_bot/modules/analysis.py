"""وحدة التحليل الفني واتخاذ القرار"""
import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import config

logger = logging.getLogger(__name__)

class TechnicalAnalyzer:
    """تحليل بيانات السوق وإنشاء إشارات التداول"""
    
    def __init__(self):
        """تهيئة محلل التحليل الفني"""
        self.rsi_period = config.RSI_PERIOD
        self.rsi_oversold = config.RSI_OVERSOLD
        self.rsi_overbought = config.RSI_OVERBOUGHT
        self.ema_fast = config.EMA_FAST
        self.ema_slow = config.EMA_SLOW
        self.macd_fast = config.MACD_FAST
        self.macd_slow = config.MACD_SLOW
        self.macd_signal = config.MACD_SIGNAL
        
        logger.info('📈 تم تهيئة محلل التحليل الفني')
    
    def calculate_rsi(self, prices: List[float], period: int = None) -> Optional[float]:
        """حساب مؤشر القوة النسبية (RSI)"""
        if period is None:
            period = self.rsi_period
        
        if len(prices) < period + 1:
            logger.warning(f'⚠️ بيانات غير كافية لحساب RSI (يجب {period + 1} على الأقل)')
            return None
        
        try:
            df = pd.DataFrame(prices, columns=['close'])
            delta = df['close'].diff()
            
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
            
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            
            return round(rsi.iloc[-1], 2)
            
        except Exception as e:
            logger.error(f'❌ خطأ في حساب RSI: {e}')
            return None
    
    def calculate_ema(self, prices: List[float], period: int) -> Optional[float]:
        """حساب المتوسط المتحرك الأسي (EMA)"""
        if len(prices) < period:
            logger.warning(f'⚠️ بيانات غير كافية لحساب EMA-{period}')
            return None
        
        try:
            df = pd.DataFrame(prices, columns=['close'])
            ema = df['close'].ewm(span=period, adjust=False).mean()
            return round(ema.iloc[-1], 2)
            
        except Exception as e:
            logger.error(f'❌ خطأ في حساب EMA: {e}')
            return None
    
    def analyze(self, klines: List[Dict]) -> Optional[Dict]:
        """تحليل شامل للبيانات وإنشاء المؤشرات"""
        try:
            if not klines or len(klines) < 50:
                logger.warning('⚠️ بيانات غير كافية للتحليل')
                return None
            
            # استخراج الأسعار
            close_prices = [k['close'] for k in klines]
            current_price = close_prices[-1]
            
            # حساب المؤشرات
            rsi = self.calculate_rsi(close_prices)
            ema_fast_value = self.calculate_ema(close_prices, self.ema_fast)
            ema_slow_value = self.calculate_ema(close_prices, self.ema_slow)
            
            # الحجم
            volume = klines[-1]['volume']
            avg_volume = sum([k['volume'] for k in klines[-20:]]) / 20
            
            analysis = {
                'timestamp': klines[-1]['timestamp'],
                'price': current_price,
                'rsi': rsi,
                'ema_fast': ema_fast_value,
                'ema_slow': ema_slow_value,
                'volume': volume,
                'avg_volume': avg_volume,
                'volume_ratio': round(volume / avg_volume, 2) if avg_volume > 0 else 0
            }
            
            return analysis
            
        except Exception as e:
            logger.error(f'❌ خطأ في التحليل: {e}')
            return None
    
    def generate_signal(self, analysis: Dict) -> str:
        """إنشاء إشارة تداول (BUY, SELL, HOLD)"""
        try:
            if not analysis:
                return 'HOLD'
            
            signals = []
            reasons = []
            
            # إشارة RSI
            rsi = analysis.get('rsi')
            if rsi:
                if rsi < self.rsi_oversold:
                    signals.append('BUY')
                    reasons.append(f'RSI({rsi}) < {self.rsi_oversold} (ذروة بيع)')
                elif rsi > self.rsi_overbought:
                    signals.append('SELL')
                    reasons.append(f'RSI({rsi}) > {self.rsi_overbought} (ذروة شراء)')
            
            # إشارة EMA Crossover
            ema_fast = analysis.get('ema_fast')
            ema_slow = analysis.get('ema_slow')
            if ema_fast and ema_slow:
                if ema_fast > ema_slow:
                    signals.append('BUY')
                    reasons.append(f'EMA Fast({ema_fast}) > EMA Slow({ema_slow}) (اتجاه صاعد)')
                elif ema_fast < ema_slow:
                    signals.append('SELL')
                    reasons.append(f'EMA Fast({ema_fast}) < EMA Slow({ema_slow}) (اتجاه هابط)')
            
            # تحديد الإشارة النهائية
            if not signals:
                final_signal = 'HOLD'
                decision_reason = 'لا توجد إشارات واضحة'
            else:
                buy_count = signals.count('BUY')
                sell_count = signals.count('SELL')
                
                if buy_count > sell_count:
                    final_signal = 'BUY'
                    decision_reason = f'إشارات شراء: {buy_count}, إشارات بيع: {sell_count}'
                elif sell_count > buy_count:
                    final_signal = 'SELL'
                    decision_reason = f'إشارات بيع: {sell_count}, إشارات شراء: {buy_count}'
                else:
                    final_signal = 'HOLD'
                    decision_reason = f'إشارات متضاربة (شراء: {buy_count}, بيع: {sell_count})'
            
            # تسجيل القرار
            logger.info(f'\n📈 التحليل:')
            logger.info(f'  💵 السعر: {analysis.get("price")}')
            for reason in reasons:
                logger.info(f'  • {reason}')
            logger.info(f'  🎯 الإشارة: {final_signal} - {decision_reason}')
            
            return final_signal
            
        except Exception as e:
            logger.error(f'❌ خطأ في إنشاء الإشارة: {e}')
            return 'HOLD'

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    print('✅ وحدة التحليل الفني جاهزة!')
