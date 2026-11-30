"""Non-recursive real-set benchmark; psutil is an optional development dependency."""
import argparse,json,platform,subprocess,sys,threading,time
from pathlib import Path
import psutil
from line_sticker_pipeline.paths import PathManager


def main():
    parser=argparse.ArgumentParser();parser.add_argument('source');parser.add_argument('destination')
    parser.add_argument('--expected-per-sheet',type=int,required=True);args=parser.parse_args()
    source=PathManager.resolve(args.source);dest=PathManager.resolve(args.destination)
    if dest.exists():raise ValueError('Use a new destination')
    command=[sys.executable,str(Path(__file__).with_name('test_real_set.py')),str(source),str(dest),
             '--expected-per-sheet',str(args.expected_per_sheet),'--no-recursive','--alpha-haze-cleanup']
    started=time.perf_counter();samples=[];cpu={};events=[];lines=[]
    proc=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace')
    root=psutil.Process(proc.pid)
    def read():
        for line in proc.stdout:
            lines.append(line);parts=line.split()
            if parts and parts[0] in {'PREFLIGHT','SCAN','PROCESS','QA','EXPORT','VISUAL_QA','DONE'}:
                events.append({'stage':parts[0],'elapsed_seconds':time.perf_counter()-started,'message':line.strip()})
    reader=threading.Thread(target=read);reader.start()
    while proc.poll() is None:
        rss=0
        try: processes=[root]+root.children(recursive=True)
        except psutil.Error: processes=[]
        for process in processes:
            try:
                key=(process.pid,process.create_time());t=process.cpu_times()
                cpu[key]=max(cpu.get(key,0),t.user+t.system);rss+=process.memory_info().rss
            except psutil.Error:pass
        samples.append(rss);time.sleep(.1)
    reader.join();wall=time.perf_counter()-started
    result={'exit_code':proc.returncode,'wall_seconds':wall,'sampled_tree_cpu_seconds':sum(cpu.values()),
            'sampled_tree_cpu_percent_one_core':100*sum(cpu.values())/wall,
            'sampled_tree_peak_rss_bytes':max(samples,default=0),'sample_interval_seconds':.1,
            'sample_count':len(samples),'logical_cpus':psutil.cpu_count(),'platform':platform.platform(),
            'python':sys.version,'events':events,
            'limitations':'Sampled RSS sum can double-count shared pages. CPU may miss short-lived processes/final intervals. One run is not a controlled speed comparison. Includes preflight, IO, export and visual QA.'}
    if not dest.exists():raise RuntimeError('Run failed before output creation: '+''.join(lines))
    (dest/'benchmark.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    (dest/'benchmark.log').write_text(''.join(lines),encoding='utf-8')
    print(json.dumps(result,indent=2));sys.exit(proc.returncode)

if __name__=='__main__':main()
