from pathlib import Path
p=Path('/root/cam-m12-final/qual-final/reconnect-final.py')
s=p.read_text().replace('''        print(json.dumps({"node_name": node_name, "killed": killed, "reconnected": stats,
                          "consumer_rc": final.returncode,
                          "consumer_stderr": final.stderr[-500:],''','''        print(json.dumps({"node_name": node_name, "killed": killed, "reconnected": stats,
                          "consumer_rc": final.returncode,
                          "final_stderr_len": len(final.stderr),
                          "final_stderr_head": final.stderr[:500],
                          "consumer_stderr": final.stderr[-500:],''')
p.write_text(s)
