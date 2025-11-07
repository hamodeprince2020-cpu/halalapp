#!/bin/bash
# سكريبت تشغيل البوت

echo "🚀 بدء تشغيل روبوت التداول الحلال..."
echo ""

# التحقق من المتطلبات
python3 -c "import pybit, pandas, numpy" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "📦 تثبيت المكتبات المطلوبة..."
    pip3 install -q -r requirements.txt
fi

# التحقق من ملف .env
if [ ! -f .env ]; then
    echo "⚠️  ملف .env غير موجود، نسخ من .env.example"
    cp .env.example .env
fi

# إنشاء مجلد logs
mkdir -p logs

# تشغيل البوت
echo "✅ جميع المتطلبات جاهزة"
echo ""
python3 main.py
