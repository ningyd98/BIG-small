from pathlib import Path
import json,hashlib
r=Path(__file__).resolve().parent
root=Path('experiments/results');cache=Path('../../local-verification')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
alloc=sorted(root.glob('g1-complete-cv-repair-*/batches/train-*/allocation.json'))+sorted(root.glob('g1-visibility-pose-repair-*/batches/train-*/allocation.json'))
alloc+=sorted(cache.glob('g1-marker-mount-*/trials/allocation.json'))+sorted(cache.glob('g1-first-refusal-dual-*/trials/allocation.json'))
for leaf in ['translated','terminal-visibility']:
 alloc+=sorted(cache.glob('round-proposal-exp-*/'+leaf+'/episodes/allocation.json'))
refs=[r.parent/f/'plan.md' for f in ['round-proposal-translated-overhead-20261124','round-proposal-terminal-visibility-20261124','round-g1-marker-mount-20261124']]
prior=r.parent/'round-g1-late-phase-localization-20261130'
d=dict(base='c1f4132b2a844efa2e7a09ecbb78fe3ada2217bb',scope='only enumerated nonformal explicitly developmental/train action slots; never read B03, validation/holdout or formal original bytes',primary='all unique actual exposure ids acquired during MOVE_TO_REGION PLACE RELEASE RETREAT; list all reached cases; accept only archived live chosen same-frame physical object top estimate or exact equivalent with verified depth, instant, same geometry; freeze predictions before truth; publish all refusals and abstentions',roots={'new_train':['experiments/results/g1-complete-cv-repair-*/batches/train-*','experiments/results/g1-visibility-pose-repair-*/batches/train-*'],'earlier_development':['g1-marker-mount*/trials','g1-first-refusal-dual*/trials','round-proposal-exp*/translated/episodes','round-proposal-exp*/terminal-visibility/episodes'],'ancillary':'inventory explicit dense-fit-01/02 supervised source and original single-marker developmental jobs if role is confirmed by preregistration; unproven identity excluded'},manifests={str(p):sha(p) for p in alloc},inputs={str(p):sha(p) for p in refs+[prior/'step-report.md',r.parent/'round-g1-archived-online-localization-20261130'/'step-report.md']},conditional='only if actual acquired online selections bind the late exposure; separate archived controls/teacher, images alone, and other jobs. Otherwise report missing source and investigate genuine capture entry',actual_runs=0)
(r/'plan.json').write_text(json.dumps(d,indent=2)+'\n');(r/'plan.md').write_text('# 晚阶段同曝光在线选择目录普查\n\n先按已明确的开发分配登记实验根、每份分配摘要和全动作清单，按原作业与曝光身份去重，正常在线选中顶面中心及原拒绝逐项核对。只在晚阶段存在可比选择时先封预测再读独立几何真值。单标/多标、监督原图、首停和未采集各自报告。正式、留出、B03、远程及任何新增物理动作均排除。若有缺口核对正常采图接口是否已有保留机制。\n')
print(len(alloc))
