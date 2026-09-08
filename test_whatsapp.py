"""
Quick test: sends a sample WhatsApp message using the same
send_whatsapp() function the real bot uses, without logging into
VULMS. Run this once to confirm your WhatsApp setup works.
"""

from check_lms import send_whatsapp

send_whatsapp("Test: CS101 mai naya Quiz aya hai (0 -> 1)")
print("Test message sent - check your WhatsApp.")