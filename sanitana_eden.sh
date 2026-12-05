#!/bin/bash

set -x

IP=192.168.1.1

printf "HF-A11ASSISTHREAD" | socat - UDP4-DATAGRAM:192.168.1.255:48899,broadcast,bind=:48899
#printf "HF-A11ASSISTHREAD" | socat - UDP4-DATAGRAM:$IP:48899,bind=:48899
echo
printf "+ok" | socat - UDP4-DATAGRAM:$IP:48899,bind=:48899
# List all commands
#printf "AT+H\r" | socat - UDP4-DATAGRAM:$IP:48899,bind=:48899

printf "AT+WSSSID\r" | socat - UDP4-DATAGRAM:$IP:48899,bind=:48899
printf "AT+WSSSID=<SSID>\r" | socat - UDP4-DATAGRAM:$IP:48899,bind=:48899
printf "AT+WSSSID\r" | socat - UDP4-DATAGRAM:$IP:48899,bind=:48899

printf "AT+WSKEY\r" | socat - UDP4-DATAGRAM:$IP:48899,bind=:48899
printf "AT+WSKEY=WPA2PSK,AES,<PASSWORD>\r" | socat - UDP4-DATAGRAM:$IP:48899,bind=:48899
printf "AT+WSKEY\r" | socat - UDP4-DATAGRAM:$IP:48899,bind=:48899

printf "AT+WANN\r" | socat - UDP4-DATAGRAM:$IP:48899,bind=:48899
printf "AT+WSLK\r" | socat - UDP4-DATAGRAM:$IP:48899,bind=:48899
printf "AT+MDCH\r" | socat - UDP4-DATAGRAM:$IP:48899,bind=:48899

printf "AT+WMODE\r" | socat - UDP4-DATAGRAM:$IP:48899,bind=:48899
printf "AT+WMODE=APSTA\r" | socat - UDP4-DATAGRAM:$IP:48899,bind=:48899
printf "AT+WMODE\r" | socat - UDP4-DATAGRAM:$IP:48899,bind=:48899

# Copy User Parameters to Factory Default settings
#printf "AT+CFGTF\r" | socat - UDP4-DATAGRAM:$IP:48899,bind=:48899

# Reboot module
printf "AT+Z\r" | socat - UDP4-DATAGRAM:$IP:48899,bind=:48899

exit 0

printf "AT+TMODE\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
printf "AT+UART\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
printf "AT+UARTF\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
printf "AT+NETP\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
printf "AT+LPTIO\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
printf "AT+WSSSID\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
printf "AT+WSKEY\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
printf "AT+WANN\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
printf "AT+WSMAC\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
printf "AT+WSLK\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
printf "AT+WSLQ\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
printf "AT+WSDNS\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
printf "AT+LANN\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
printf "AT+WAP\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
printf "AT+WAKEY\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
printf "AT+WAMAC\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
printf "AT+WADHCP\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
printf "AT+WALK\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
printf "AT+WEBU\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
printf "AT+Z\r" | socat - UDP4-DATAGRAM:192.168.1.1:48899,bind=:48899
