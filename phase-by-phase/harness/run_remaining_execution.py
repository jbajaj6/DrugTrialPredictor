import hashlib,json,os,signal,subprocess,sys,time,shutil
from pathlib import Path
import supervisor as s
c=json.loads(sys.argv[1]);root=Path("phase-by-phase").resolve()
folder=root/"data/processed"/c["supervisor"];db=s.connect(folder/"state.sqlite")
for pin in c.get("pins",[]):
    assert hashlib.sha256((root/pin[0]).read_bytes()).hexdigest()==pin[1], "Pinned approval/source changed"
usage=s.read_weekly_usage();s.check_reserve(usage,reserve_percent=7,projected_percent=1,margin_percent=1)
assert usage["used_percent"]<90
if not db.execute("SELECT 1 FROM tasks WHERE id=?",(c["task"],)).fetchone():
    s.add_task(db,task_id=c["task"],kind="structured",prompt=c["description"],model="deterministic-local-python",max_seconds=3600,projected_percent=1)
log=folder/c["log"];task,attempt=s.prepare_attempt(db,c["task"],c["strategy"],log)
command=[sys.executable,"-u"]+c["args"];started=time.monotonic();last_guard=started;failure="";code=1
with log.open("x") as stream:
    stream.write(json.dumps({"command":command,"initial_live_usage":usage,"pins":c.get("pins",[])})+"\n");stream.flush()
    process=subprocess.Popen(command,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True,env=os.environ.copy())
    db.execute("UPDATE attempts SET process_group_id=? WHERE id=?",(process.pid,attempt))
    print(json.dumps({"started_task":c["task"],"attempt_id":attempt,"pid":process.pid,"log":str(log)}),flush=True)
    try:
        while process.poll() is None:
            if time.monotonic()-started>=min(3600,c.get("remaining_seconds",3600)):raise TimeoutError("Original cumulative task cap")
            if not c.get("inner_guard",True) and time.monotonic()-last_guard>=60:
                u=s.read_weekly_usage();s.check_reserve(u,reserve_percent=7,projected_percent=1,margin_percent=1)
                if u["used_percent"]>=90 or shutil.disk_usage(root).free<8*1024**3:raise RuntimeError("Resource limit")
                stream.write(json.dumps({"outer_usage":u})+"\n");stream.flush();last_guard=time.monotonic()
            time.sleep(5)
        code=process.returncode
    except BaseException as error:
        failure=repr(error);os.killpg(process.pid,signal.SIGTERM)
        try:process.wait(timeout=15)
        except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait()
        code=process.returncode
s.finish_attempt(db,attempt,code,failure)
print(json.dumps({"finished_task":c["task"],"attempt_id":attempt,"exit_code":code,"seconds":time.monotonic()-started,"failure":failure}),flush=True)
sys.exit(code)
