"""وحدة إدارة قاعدة البيانات SQLite"""
import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)

class TradingDatabase:
    """إدارة قاعدة البيانات للبوت"""
    
    def __init__(self, db_path: str = 'trading_bot.db'):
        """تهيئة قاعدة البيانات"""
        self.db_path = db_path
        self.conn = None
        self.create_tables()
    
    def connect(self):
        """الاتصال بقاعدة البيانات"""
        try:
            self.conn = sqlite3.connect(self.db_path)
            self.conn.row_factory = sqlite3.Row
            return True
        except Exception as e:
            logger.error(f'خطأ في الاتصال بقاعدة البيانات: {e}')
            return False
    
    def close(self):
        """إغلاق الاتصال"""
        if self.conn:
            self.conn.close()
    
    def create_tables(self):
        """إنشاء الجداول المطلوبة"""
        if not self.connect():
            return
        
        try:
            cursor = self.conn.cursor()
            
            # جدول الصفقات
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trade_id TEXT UNIQUE NOT NULL,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL,
                    type TEXT NOT NULL,
                    quantity REAL NOT NULL,
                    entry_price REAL NOT NULL,
                    stop_loss REAL,
                    take_profit REAL,
                    exit_price REAL,
                    profit_loss REAL,
                    profit_loss_percentage REAL,
                    status TEXT NOT NULL,
                    entry_time TEXT NOT NULL,
                    exit_time TEXT,
                    strategy_data TEXT,
                    notes TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # جدول القرارات والإشارات
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS signals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    signal TEXT NOT NULL,
                    price REAL NOT NULL,
                    rsi REAL,
                    ema_fast REAL,
                    ema_slow REAL,
                    macd REAL,
                    macd_signal REAL,
                    volume REAL,
                    analysis_data TEXT,
                    timestamp TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # جدول الأخطاء
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS errors (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    error_type TEXT NOT NULL,
                    error_message TEXT NOT NULL,
                    stack_trace TEXT,
                    context TEXT,
                    timestamp TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # جدول الإحصائيات اليومية
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS daily_stats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT UNIQUE NOT NULL,
                    total_trades INTEGER DEFAULT 0,
                    winning_trades INTEGER DEFAULT 0,
                    losing_trades INTEGER DEFAULT 0,
                    total_profit_loss REAL DEFAULT 0,
                    win_rate REAL DEFAULT 0,
                    account_balance REAL DEFAULT 0,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # جدول حالة النظام
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS system_status (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    status TEXT NOT NULL,
                    message TEXT,
                    data TEXT,
                    timestamp TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            self.conn.commit()
            logger.info('✅ تم إنشاء جداول قاعدة البيانات بنجاح')
            
        except Exception as e:
            logger.error(f'❌ خطأ في إنشاء الجداول: {e}')
        finally:
            self.close()
    
    # ==================== عمليات الصفقات ====================
    
    def save_trade(self, trade_data: Dict) -> bool:
        """حفظ صفقة جديدة"""
        if not self.connect():
            return False
        
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT INTO trades (
                    trade_id, symbol, side, type, quantity, entry_price,
                    stop_loss, take_profit, status, entry_time, strategy_data
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                trade_data['trade_id'],
                trade_data['symbol'],
                trade_data['side'],
                trade_data['type'],
                trade_data['quantity'],
                trade_data['entry_price'],
                trade_data.get('stop_loss'),
                trade_data.get('take_profit'),
                trade_data['status'],
                trade_data['entry_time'],
                json.dumps(trade_data.get('strategy_data', {}))
            ))
            self.conn.commit()
            logger.info(f'✅ تم حفظ الصفقة: {trade_data["trade_id"]}')
            return True
        except Exception as e:
            logger.error(f'❌ خطأ في حفظ الصفقة: {e}')
            return False
        finally:
            self.close()
    
    def update_trade(self, trade_id: str, update_data: Dict) -> bool:
        """تحديث بيانات صفقة"""
        if not self.connect():
            return False
        
        try:
            cursor = self.conn.cursor()
            
            # بناء استعلام التحديث
            fields = []
            values = []
            for key, value in update_data.items():
                if key == 'strategy_data':
                    value = json.dumps(value)
                fields.append(f'{key} = ?')
                values.append(value)
            
            values.append(trade_id)
            query = f"UPDATE trades SET {', '.join(fields)} WHERE trade_id = ?"
            
            cursor.execute(query, values)
            self.conn.commit()
            logger.info(f'✅ تم تحديث الصفقة: {trade_id}')
            return True
        except Exception as e:
            logger.error(f'❌ خطأ في تحديث الصفقة: {e}')
            return False
        finally:
            self.close()
    
    def get_open_trades(self) -> List[Dict]:
        """الحصول على الصفقات المفتوحة"""
        if not self.connect():
            return []
        
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT * FROM trades WHERE status = 'OPEN' ORDER BY entry_time DESC")
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f'❌ خطأ في جلب الصفقات المفتوحة: {e}')
            return []
        finally:
            self.close()
    
    def get_trade_by_id(self, trade_id: str) -> Optional[Dict]:
        """الحصول على صفقة بواسطة ID"""
        if not self.connect():
            return None
        
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT * FROM trades WHERE trade_id = ?", (trade_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        except Exception as e:
            logger.error(f'❌ خطأ في جلب الصفقة: {e}')
            return None
        finally:
            self.close()
    
    # ==================== عمليات الإشارات ====================
    
    def save_signal(self, signal_data: Dict) -> bool:
        """حفظ إشارة تداول"""
        if not self.connect():
            return False
        
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT INTO signals (
                    symbol, signal, price, rsi, ema_fast, ema_slow,
                    macd, macd_signal, volume, analysis_data, timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                signal_data['symbol'],
                signal_data['signal'],
                signal_data['price'],
                signal_data.get('rsi'),
                signal_data.get('ema_fast'),
                signal_data.get('ema_slow'),
                signal_data.get('macd'),
                signal_data.get('macd_signal'),
                signal_data.get('volume'),
                json.dumps(signal_data.get('analysis_data', {})),
                signal_data['timestamp']
            ))
            self.conn.commit()
            return True
        except Exception as e:
            logger.error(f'❌ خطأ في حفظ الإشارة: {e}')
            return False
        finally:
            self.close()
    
    # ==================== عمليات الأخطاء ====================
    
    def log_error(self, error_type: str, error_message: str, stack_trace: str = '', context: str = '') -> bool:
        """تسجيل خطأ"""
        if not self.connect():
            return False
        
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT INTO errors (error_type, error_message, stack_trace, context, timestamp)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                error_type,
                error_message,
                stack_trace,
                context,
                datetime.now().isoformat()
            ))
            self.conn.commit()
            return True
        except Exception as e:
            logger.error(f'❌ خطأ في تسجيل الخطأ: {e}')
            return False
        finally:
            self.close()
    
    # ==================== الإحصائيات ====================
    
    def update_daily_stats(self, date: str, stats: Dict) -> bool:
        """تحديث الإحصائيات اليومية"""
        if not self.connect():
            return False
        
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO daily_stats (
                    date, total_trades, winning_trades, losing_trades,
                    total_profit_loss, win_rate, account_balance
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                date,
                stats['total_trades'],
                stats['winning_trades'],
                stats['losing_trades'],
                stats['total_profit_loss'],
                stats['win_rate'],
                stats['account_balance']
            ))
            self.conn.commit()
            return True
        except Exception as e:
            logger.error(f'❌ خطأ في تحديث الإحصائيات: {e}')
            return False
        finally:
            self.close()
    
    def get_statistics(self, days: int = 30) -> Dict:
        """الحصول على إحصائيات عامة"""
        if not self.connect():
            return {}
        
        try:
            cursor = self.conn.cursor()
            
            # إجمالي الصفقات
            cursor.execute("SELECT COUNT(*) as total FROM trades")
            total_trades = cursor.fetchone()['total']
            
            # الصفقات المغلقة
            cursor.execute("SELECT COUNT(*) as closed FROM trades WHERE status = 'CLOSED'")
            closed_trades = cursor.fetchone()['closed']
            
            # الصفقات الرابحة والخاسرة
            cursor.execute("SELECT COUNT(*) as winning FROM trades WHERE status = 'CLOSED' AND profit_loss > 0")
            winning_trades = cursor.fetchone()['winning']
            
            cursor.execute("SELECT COUNT(*) as losing FROM trades WHERE status = 'CLOSED' AND profit_loss < 0")
            losing_trades = cursor.fetchone()['losing']
            
            # إجمالي الربح/الخسارة
            cursor.execute("SELECT SUM(profit_loss) as total_pl FROM trades WHERE status = 'CLOSED'")
            total_pl = cursor.fetchone()['total_pl'] or 0
            
            # نسبة النجاح
            win_rate = (winning_trades / closed_trades * 100) if closed_trades > 0 else 0
            
            return {
                'total_trades': total_trades,
                'closed_trades': closed_trades,
                'open_trades': total_trades - closed_trades,
                'winning_trades': winning_trades,
                'losing_trades': losing_trades,
                'win_rate': round(win_rate, 2),
                'total_profit_loss': round(total_pl, 2)
            }
        except Exception as e:
            logger.error(f'❌ خطأ في جلب الإحصائيات: {e}')
            return {}
        finally:
            self.close()
    
    # ==================== حالة النظام ====================
    
    def save_system_status(self, status: str, message: str = '', data: Dict = None) -> bool:
        """حفظ حالة النظام"""
        if not self.connect():
            return False
        
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT INTO system_status (status, message, data, timestamp)
                VALUES (?, ?, ?, ?)
            ''', (
                status,
                message,
                json.dumps(data) if data else '',
                datetime.now().isoformat()
            ))
            self.conn.commit()
            return True
        except Exception as e:
            logger.error(f'❌ خطأ في حفظ حالة النظام: {e}')
            return False
        finally:
            self.close()

# اختبار قاعدة البيانات
if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    db = TradingDatabase('test_trading_bot.db')
    print('✅ تم إنشاء قاعدة البيانات بنجاح!')
    print('📊 الإحصائيات:', db.get_statistics())