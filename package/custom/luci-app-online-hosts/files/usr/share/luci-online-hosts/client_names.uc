// Portable NetBIOS transport for older LuCI with nixio rather than ucode socket.
import { popen } from 'fs';
export function netbios_names(addresses) {
 let valid=filter(addresses, ip=>!!match(ip,/^\d+\.\d+\.\d+\.\d+$/));
 if(!length(valid)) return {};
 let p=popen('/usr/bin/lua /usr/share/luci-online-hosts/netbios.lua '+join(' ',valid),'r');
 if(!p) return {};
 let text=p.read('all');p.close();
 try {return json(text||'{}');} catch(e){return {};}
};
