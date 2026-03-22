from socket import *
import os
import sys
import struct
import time
import select

ICMP_ECHO_REQUEST = 8


def checksum(data):
   csum = 0
   countTo = (len(data) // 2) * 2
   count = 0

   while count < countTo:
       thisVal = data[count + 1] * 256 + data[count]
       csum = csum + thisVal
       csum = csum & 0xffffffff
       count = count + 2

   if countTo < len(data):
       csum = csum + data[len(data) - 1]
       csum = csum & 0xffffffff

   csum = (csum >> 16) + (csum & 0xffff)
   csum = csum + (csum >> 16)
   answer = ~csum
   answer = answer & 0xffff
   answer = answer >> 8 | (answer << 8 & 0xff00)
   return answer


def receiveOnePing(mySocket, ID, timeout, destAddr):
   timeLeft = timeout

   while True:
       startedSelect = time.time()
       whatReady = select.select([mySocket], [], [], timeLeft)
       howLongInSelect = time.time() - startedSelect

       if whatReady[0] == []:
           return "Request timed out."

       timeReceived = time.time()
       recPacket, addr = mySocket.recvfrom(1024)

       ipHeaderLen = (recPacket[0] & 0x0F) * 4
       icmpHeader = recPacket[ipHeaderLen:ipHeaderLen + 8]

       icmpType, code, recvChecksum, packetID, sequence = struct.unpack("bbHHh", icmpHeader)

       if icmpType == 0 and packetID == ID:
           bytesInDouble = struct.calcsize("d")
           timeSent = struct.unpack(
               "d",
               recPacket[ipHeaderLen + 8:ipHeaderLen + 8 + bytesInDouble]
           )[0]
           return timeReceived - timeSent

       timeLeft = timeLeft - howLongInSelect
       if timeLeft <= 0:
           return "Request timed out."


def sendOnePing(mySocket, destAddr, ID):
   myChecksum = 0
   header = struct.pack("bbHHh", ICMP_ECHO_REQUEST, 0, myChecksum, ID, 1)
   data = struct.pack("d", time.time())

   myChecksum = checksum(header + data)
   myChecksum = htons(myChecksum)

   header = struct.pack("bbHHh", ICMP_ECHO_REQUEST, 0, myChecksum, ID, 1)
   packet = header + data

   mySocket.sendto(packet, (destAddr, 1))


def doOnePing(destAddr, timeout):
   icmp = getprotobyname("icmp")
   mySocket = socket(AF_INET, SOCK_RAW, icmp)
   myID = os.getpid() & 0xFFFF

   sendOnePing(mySocket, destAddr, myID)
   delay = receiveOnePing(mySocket, myID, timeout, destAddr)

   mySocket.close()
   return delay


def ping(host, timeout=1, count=4):
   dest = gethostbyname(host)
   print(f"Pinging {host} [{dest}] using Python:", flush=True)
   print("", flush=True)

   for i in range(count):
       try:
           delay = doOnePing(dest, timeout)
           print(f"Ping {i+1}: {delay}", flush=True)
       except PermissionError:
           print("Permission error: run with sudo.", flush=True)
           return
       except Exception as e:
           print(f"Error: {e}", flush=True)
           return

       time.sleep(1)


ping("google.com")
ping("bbc.co.uk")
ping("baidu.com")
ping("uol.com.br")

