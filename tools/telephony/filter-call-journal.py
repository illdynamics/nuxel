import sys,json,re
for line in sys.stdin:
 try: j=json.loads(line)
 except ValueError: continue
 m=j.get('MESSAGE',''); out={'monotonic_us':j.get('__MONOTONIC_TIMESTAMP'),'unit':j.get('_SYSTEMD_UNIT'),'comm':j.get('_COMM'),'realtime_us':j.get('__REALTIME_TIMESTAMP')}
 try:
  v=json.loads(m)
  event=v.get('event','')
  if not re.fullmatch(r'[a-zA-Z0-9_:-]{1,80}',event):continue
  out['event']=event
  for k in ('id','state','rc','errno','registered','rx_packets','tx_packets','underruns','code','sport','dport','sent','duration_s','wall_duration_s','capture_frames','playback_frames','tx','rx','reason','missed','dir','codec','pt','rtp_tx','rtp_rx','xruns','handshake','sdp_codec','active','route','from_len','to_len','via_len','call_id_len','from_tag_len','to_tag_len','cseq','to_display','rr_len','sdp_len','content_len','wire_len'):
   if k in v and (isinstance(v[k],(int,bool)) or (k in ('state','reason','dir','route','codec','sdp_codec') and isinstance(v[k],str) and re.fullmatch(r'[a-zA-Z0-9_.:+/-]{1,80}',v[k]))):out[k]=v[k]
  if v.get('method') in ['INVITE','ACK','BYE','CANCEL','PRACK','UPDATE','INFO']:out['method']=v['method']
 except (ValueError,TypeError):
  tags=[s for s in ['incoming offer','ring_start','ring_stop','presentation requested','presentation unavailable','notification unavailable','FOCUS','ACTIVATE','INVITE','CANCEL','BYE','underrun','xrun','ABOX','abox','pcm','PipeWire','WirePlumber','DialerProbe'] if s in m]
  if not tags:continue
  out['tags']=tags
 print(json.dumps(out),flush=True)
