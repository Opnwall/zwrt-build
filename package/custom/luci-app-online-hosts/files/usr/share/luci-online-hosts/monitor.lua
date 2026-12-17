#!/usr/bin/lua
local json=require('luci.jsonc')
local nixio=require('nixio')
local function read(p) local f=io.open(p);if not f then return nil end local s=f:read('*a');f:close();return s end
local function save(p,v) local f=assert(io.open(p..'.new','w'));f:write(json.stringify(v));f:close();os.rename(p..'.new',p) end
local function uptime() return tonumber((read('/proc/uptime') or ''):match('^[%d.]+')) or 0 end
local function subnet()
 local f=io.popen('ubus call network.interface.lan status');local d=json.parse(f:read('*a')) or {};f:close()
 local a=(d['ipv4-address'] or {})[1];return a,d.l3_device or 'br-lan'
end
local function number(ip) local a,b,c,d=ip:match('^(%d+)%.(%d+)%.(%d+)%.(%d+)$');if not a then return nil end return ((tonumber(a)*256+tonumber(b))*256+tonumber(c))*256+tonumber(d) end
local function normalize(ip)
 if not ip:find(':',1,true) then return ip end
 local left,right=ip:match('^(.-)::(.-)$');local words={}
 local function add(part) for w in part:gmatch('[^:]+') do words[#words+1]=string.format('%x',tonumber(w,16) or 0) end end
 if left then local a,b={},{};for w in left:gmatch('[^:]+') do a[#a+1]=w end;for w in right:gmatch('[^:]+') do b[#b+1]=w end;add(left);for i=1,8-#a-#b do words[#words+1]='0' end;add(right) else add(ip) end
 return table.concat(words,':')
end
local function owners()
 local a,dev=subnet();local map={};if not a then return map end
 local size=2^(32-a.mask);local net=math.floor(number(a.address)/size)
 for line in (read('/proc/net/arp') or ''):gmatch('[^\n]+') do
  local ip,_,flags,mac,_,iface=line:match('^(%S+)%s+(%S+)%s+(%S+)%s+(%S+)%s+(%S+)%s+(%S+)')
  local n=ip and number(ip)
  if n and iface==dev and tonumber(flags)==2 and mac~='00:00:00:00:00:00' and math.floor(n/size)==net and ip~=a.address then map[ip]=mac:upper() end
 end
 local allowed={};for _,mac in pairs(map) do allowed[mac]=true end
 local f=io.popen('/sbin/ip -6 neigh show dev '..dev)
 if f then for line in f:lines() do local ip,mac=line:match('^(%S+)%s+lladdr%s+([%x:]+)');if ip and allowed[mac:upper()] and not line:find('FAILED',1,true) then map[normalize(ip)]=mac:upper() end end;f:close() end
 return map
end
local statepath='/tmp/luci-online-hosts/state.json'
local boot=(read('/proc/sys/kernel/random/boot_id') or ''):gsub('%s','')
local prior=json.parse(read(statepath) or '{}') or {}
if prior.boot~=boot then prior={} end
local firstSample=not prior.time
local totals=prior.traffic or {};local previous=prior.flows or {};local last=prior.time or uptime()
local function sample()
 local now=uptime();local dt=now-last;local map=owners();local rates,connections,flows={},{},{}
 for ip,mac in pairs(map) do rates[ip]={ready=true,mac=mac,upload=0,download=0};connections[mac]=0;totals[mac]=totals[mac] or {upload=0,download=0} end
 local f=io.open('/proc/net/nf_conntrack') or io.open('/proc/net/ip_conntrack')
 if f then for line in f:lines() do
  local parts={};for key,val in line:gmatch('([%w_]+)=([^%s]+)') do parts[key]=parts[key] or {};table.insert(parts[key],val) end
  if parts.src and parts.dst and parts.bytes and #parts.src>=2 and #parts.bytes>=2 then
   local key=(line:match('^%S+%s+%d+%s+(%S+)') or '')..'|'..table.concat(parts.src,'|')..'|'..table.concat(parts.dst,'|')..'|'..table.concat(parts.sport or {},'|')..'|'..table.concat(parts.dport or {},'|')
   local up,down=tonumber(parts.bytes[1]) or 0,tonumber(parts.bytes[2]) or 0
   flows[key]={up,down};local old=previous[key] or (firstSample and {up,down} or {0,0})
   local du=math.max(0,up-old[1]);local dd=math.max(0,down-old[2])
   for ip,mac in pairs(map) do
    local u,d
    if normalize(parts.src[1])==ip then u,d=du,dd elseif normalize(parts.dst[1])==ip then u,d=dd,du end
    if u then
     totals[mac].upload=totals[mac].upload+u;totals[mac].download=totals[mac].download+d
     if dt>0 then rates[ip].upload=rates[ip].upload+u/dt;rates[ip].download=rates[ip].download+d/dt end
     if not line:find('TIME_WAIT',1,true) and not line:find('CLOSE ',1,true) then connections[mac]=connections[mac]+1 end
    end
   end
  end
 end;f:close() end
 for _,r in pairs(rates) do r.upload=math.floor(r.upload+0.5);r.download=math.floor(r.download+0.5) end
 previous=flows;last=now;firstSample=false
 local summed={};for mac,t in pairs(totals) do summed[mac]=t.upload+t.download end
 local _,lan_device=subnet()
 save('/tmp/luci-online-hosts/rates.json',{lan_device=lan_device,rates=rates,traffic=totals,totals=summed,connections=connections,arp=read('/proc/net/arp') or ''})
 save(statepath,{boot=boot,time=now,traffic=totals,flows=flows})
 return map
end
local function web(map)
 local clients,pending={},{}
 for ip,mac in pairs(map) do
  if not ip:find(':',1,true) then
  clients[ip]={ready=true,mac=mac,ports={}}
  for _,port in ipairs({80,8080,5666,443,4430,5667}) do
   local s=nixio.socket('inet','stream');if s then
    s:setblocking(false);local ok,code=s:connect(ip,port)
    if ok then table.insert(clients[ip].ports,port);s:close()
    elseif code==115 or code==11 then table.insert(pending,{fd=s,events=nixio.poll_flags('out'),ip=ip,port=port})
    else s:close() end
   end
  end
 end end
 if #pending>0 then nixio.poll(pending,250);for _,p in ipairs(pending) do
  if p.revents and p.revents~=0 and p.fd:getpeername() then table.insert(clients[p.ip].ports,p.port) end
  p.fd:close()
 end end
 save('/tmp/luci-online-hosts/web.json',{clients=clients})
end
local tick=0
while true do
 local ok,map=pcall(sample)
 if ok and tick%15==0 then pcall(web,map) end
 tick=tick+1;nixio.nanosleep(2)
end
