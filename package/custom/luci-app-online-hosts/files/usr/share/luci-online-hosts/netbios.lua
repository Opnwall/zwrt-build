#!/usr/bin/lua
local n=require('nixio');local json=require('luci.jsonc');local jobs,out={},{}
local function word(d,i) return (d:byte(i) or 0)*256+(d:byte(i+1) or 0) end
local function skip(d,i) while i<=#d do local b=d:byte(i);i=i+1;if b==0 then return i elseif b>=192 then return i+1 elseif b>63 then return nil end;i=i+b end end
local function name(d,id)
 if not d or #d<12 or word(d,1)~=id or word(d,7)~=1 then return end
 local i=13;for j=1,word(d,5) do i=skip(d,i);if not i then return end;i=i+4 end
 i=skip(d,i);if not i or i+10>#d or word(d,i)~=33 then return end
 local size=word(d,i+8);i=i+10;local count=d:byte(i);i=i+1;if not count or 1+count*18>size then return end
 local server
 for j=1,count do local v=d:sub(i,i+14):gsub('%s+$','');local suffix=d:byte(i+15);local flags=word(d,i+16)
  if flags<32768 and v:match('^[%w_][%w_.-]*$') then if suffix==0 then return v elseif suffix==32 then server=v end end;i=i+18
 end;return server
end
for i,ip in ipairs(arg) do if i>32 then break end;if ip:match('^%d+%.%d+%.%d+%.%d+$') then
 local s=n.socket('inet','dgram');s:setblocking(false);local id=(os.time()+i)%65536
 local q=string.char(math.floor(id/256),id%256)..'\0\0\0\1\0\0\0\0\0\0'..'\32CKAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA\0\0\33\0\1'
 if s:connect(ip,137) and s:send(q) then table.insert(jobs,{fd=s,events=n.poll_flags('in'),ip=ip,id=id}) else s:close() end
end end
for round=1,4 do if #jobs==0 then break end;n.poll(jobs,250);local remain={};for _,p in ipairs(jobs) do
 if p.revents and p.revents~=0 then local v=name(p.fd:recv(4096),p.id);if v then out[p.ip]=v end;p.fd:close() else table.insert(remain,p) end
end;jobs=remain end
for _,p in ipairs(jobs) do p.fd:close() end
print(json.stringify(out))
