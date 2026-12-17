#!/usr/bin/lua
-- Bounded primary-LAN discovery. UDP packets trigger kernel ARP resolution,
-- independently of whether clients answer ICMP. Never scan other interfaces.
local n=require('nixio')
local json=require('luci.jsonc')
local cursor=0
local function number(ip)
 local a,b,c,d=ip:match('^(%d+)%.(%d+)%.(%d+)%.(%d+)$')
 if not a then return end
 return ((tonumber(a)*256+tonumber(b))*256+tonumber(c))*256+tonumber(d)
end
local function address(v)
 return string.format('%d.%d.%d.%d',math.floor(v/16777216)%256,math.floor(v/65536)%256,math.floor(v/256)%256,v%256)
end
local function sweep()
 local f=io.popen('ubus call network.interface.lan status');local d=json.parse(f:read('*a')) or {};f:close()
 local a=(d['ipv4-address'] or {})[1]
 if not d.up or not a or not d.l3_device or not a.mask or a.mask<16 or a.mask>30 then return end
 local own=number(a.address);if not own then return end
 local size=2^(32-a.mask);local base=math.floor(own/size)*size;local hosts=size-2
 local s=n.socket('inet','dgram');if not s then return end
 s:setblocking(false)
 -- Limit each cycle to 254 addresses and pace at 10 packets/second.
 for i=1,math.min(hosts,254) do
  local ip=base+1+((cursor+i-1)%hosts)
  if ip~=own then
   local target=address(ip)
   -- Route check keeps discovery on the primary LAN even with overlapping routes.
   local r=io.popen('/sbin/ip -4 route get '..target)
   local route=r:read('*a');r:close()
   if route:find('dev '..d.l3_device..' ',1,true) and not route:find(' via ',1,true) then s:sendto('\0',target,9) end
  end
  n.nanosleep(0,100000000)
 end
 s:close();cursor=(cursor+math.min(hosts,254))%hosts
end
while true do pcall(sweep);n.nanosleep(120) end
