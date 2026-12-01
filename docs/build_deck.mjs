import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const BUILD = path.join(ROOT, '.build');
const VALIDATION_DIR = path.join(ROOT, '.validation');
const OUT = path.join(ROOT, 'docs', 'Event_Driven_ML_Pipeline_Presentation.pptx');
const FINAL = path.join(BUILD, 'Event_Sentiment_Final.pptx');
const SKILL = 'C:/Users/karic/.codex/plugins/cache/openai-primary-runtime/presentations/26.1123.11515/skills/presentations';
const { Presentation, PresentationFile } = await import(pathToFileURL('C:/Users/karic/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs').href);
await fs.mkdir(BUILD, { recursive: true });
await fs.mkdir(VALIDATION_DIR, { recursive: true });
await fs.mkdir(path.dirname(OUT), { recursive: true });
const ppt = Presentation.create({ slideSize: { width: 1280, height: 720 } });
const C = { ink: '#142536', muted: '#52697D', paper: '#F2F5F8', teal: '#177E89', gold: '#F3A712', white: '#FFFFFF', pale: '#DCE8ED', coral: '#D95D39' };

function text(slide, value, x, y, w, h, size=24, color=C.ink, bold=false) {
  const s=slide.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{style:'solid',fill:'none',width:0}});
  s.text=value; s.text.style={typeface:'Arial',fontSize:`${size}pt`,color,bold,verticalAlignment:'middle',wrap:true}; return s;
}
function rect(slide,x,y,w,h,fill,stroke=fill){return slide.shapes.add({geometry:'roundRect',position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:stroke,width:1},borderRadius:'rounded-lg'});}
function base(title,num,dark=false){
  const s=ppt.slides.add(); s.background.fill=dark?C.ink:C.paper;
  if(title){text(s,title,66,38,1140,55,30,dark?C.white:C.ink,true);}
  text(s,`${String(num).padStart(2,'0')}  /  12`,1110,675,100,24,10,dark?'#AFC0CA':C.muted,false);
  return s;
}
function bullets(slide,items,x=86,y=150,w=1080,size=23,color=C.ink,step=72){
  let yy=y; for(const item of items){ text(slide,'•',x,yy,30,38,size+2,C.teal,true); text(slide,item,x+38,yy,w-38,step-8,size,color,false); yy+=step; }
}
function note(slide,txt){slide.speakerNotes.text=txt;}

// Cover
{
 const s=base('',1,true);
 text(s,'ECE PARIS  |  DISTRIBUTED SYSTEMS AND AI',70,70,950,32,14,'#AFC0CA',true);
 text(s,'Event driven machine\nlearning pipeline',70,160,860,170,46,C.white,true);
 text(s,'Azure Functions • Event Grid • Container Apps',74,372,900,42,21,'#C5D6DE',false);
 rect(s,74,470,8,110,C.teal); text(s,'Project analysis and implementation',100,485,720,42,20,C.white,true);
 text(s,'2026–2027  |  Azure for Students architecture',100,530,780,34,15,'#AFC0CA',false);
 note(s,'Introduce the pipeline and its boundary: this deck explains the implementation and identifies the account-specific evidence still required.');
}
// Scope and completion
{
 const s=base('Project scope and completion status',2);
 text(s,'A review upload moves through validation, inference, storage, and a live-ready dashboard.',76,112,1080,65,24,C.teal,true);
 bullets(s,['Prepared: 3,000-row UCI dataset, TF-IDF model, API, dispatcher and worker, dashboard, CI/CD, report and walkthrough.','Pending: team Azure deployment, live alert/KQL evidence, actual cost, contribution log and live demo.','The walkthrough explains the prepared design; account-specific evidence is still required.'],82,210,1090,22,C.ink,100);
 note(s,'Be clear that code and report artifacts exist, while deployment and assessment evidence require the team account.');
}
// Architecture diagram
{
 const s=base('Event driven architecture',3);
 const nodes=[['JSON review\nupload',70,180],['Blob input',285,180],['Event Grid\ndispatcher',500,180],['Storage\nQueue',715,180],['Worker\nFunction',930,180],['FastAPI\nContainer App',930,390],['Output blob\n+ Cosmos DB',715,390],['Dashboard\n(static site)',500,390]];
 for(const [label,x,y] of nodes){rect(s,x,y,175,88,C.white,C.pale);text(s,label,x+10,y+12,155,64,18,C.ink,true);}
 for(const [x1,y1,x2,y2] of [[245,224,285,224],[460,224,500,224],[675,224,715,224],[890,224,930,224],[1018,268,1018,390]]){
  const sh=s.shapes.add({geometry:'line',position:{left:x1,top:y1,width:x2-x1,height:y2-y1},line:{style:'solid',fill:C.teal,width:3,tail:{type:'triangle'}}});
 }
 text(s,'Invalid JSON → rejected/   •   Valid review → queue → inference',115,560,1030,38,18,C.muted,false);
 text(s,'Application Insights and Log Analytics span Functions and API',205,610,910,28,15,C.muted,false);
 note(s,'Event Grid handles arrival while the queue decouples ingestion from inference. The worker saves outputs and metadata before the dashboard reads recent results.');
}
// Dataset
{
 const s=base('Dataset and classification task',4);
 text(s,'UCI sentiment reviews  |  3,000 labeled sentences  |  under 1 MB',78,120,1050,46,23,C.teal,true);
 bullets(s,['Input fields: review text and positive/negative sentiment.','Examples span Amazon, IMDb and Yelp: 1,000 per source.','Training maps the source score into two labels and uses a stratified split.','Balanced, clearly polarized examples are useful for a demo but do not reflect natural review prevalence.'],82,205,1090,21,C.ink,80);
 text(s,'UCI DOI: 10.24432/C57604  |  CC BY 4.0 attribution in README',82,560,1080,30,13,C.muted,false);
 note(s,'Source: Kotzias, D. (2015), UCI Sentiment Labelled Sentences, DOI 10.24432/C57604. UCI lists CC BY 4.0.');
}
// ML method
{
 const s=base('Model training and evaluation',5);
 const left=[['TRAIN / TEST','3,000 reviews\n2,400 train / 600 test'],['MODEL','TF-IDF unigrams + bigrams\nLogistic regression'],['BASELINE','Most frequent class\nDummyClassifier']];
 let x=80; for(const [head,body] of left){text(s,head,x,160,330,32,14,C.teal,true);text(s,body,x,205,340,95,22,C.ink,false);x+=390;}
 text(s,'Reported measures',80,375,390,36,22,C.ink,true);
 text(s,'Accuracy  •  Precision  •  Recall  •  F1  •  ROC AUC',80,425,1050,40,20,C.muted,false);
 rect(s,80,515,1090,75,'#FFF2D5','#F4D58A');
 text(s,'Held-out: accuracy 0.8167 / F1 0.8203 / AUC 0.8899; baseline accuracy 0.5000 / F1 0.0000. Model: 450 KB.',105,530,1040,40,16,C.ink,true);
 note(s,'Test scores from the committed deterministic run. The test set is class-balanced. The selected sentiment sentences are short and polarized, so these metrics should not be read as expected live customer performance.');
}
// API
{
 const s=base('Inference API and container',6);
 const endpoints=[['GET /health','readiness + model load time'],['GET /version','API and model versions'],['POST /predict','review text → sentiment + confidence'],['GET /metrics','call count + average latency']];
 let y=128; for(const [a,b] of endpoints){text(s,a,90,y,300,34,19,C.teal,true);text(s,b,420,y,740,34,19,C.ink,false);y+=76;}
 text(s,'Python 3.12  •  multi-stage slim image  •  non-root user  •  health check',90,475,1100,40,18,C.muted,false);
 text(s,'Azure Container Apps: 0.25 vCPU / 0.5 GiB  |  min 0, max 2 replicas',90,530,1100,40,18,C.muted,false);
 note(s,'The service validates one input at a time. The container build copies the model generated by the CI training step.');
}
// events
{
 const s=base('Validation, retries, and idempotency',7);
 bullets(s,['Dispatcher checks JSON extension, 2 MB size, UTF-8, exact review field, non-empty text, and 10,000-character limit.','Bad files receive a reason record under rejected/.','Valid reviews produce a compact queue message: blob name, ETag, size, event time.','Worker uses blob name + ETag as a stable identity and upserts results.','Five dequeue attempts lead to inference-requests-poison for operator review.'],84,135,1080,20,C.ink,86);
 note(s,'The storage queue absorbs bursts. A repeat delivery of the same blob version maps to the same result identity.');
}
// persistence and dashboard
{
 const s=base('Persistence and dashboard',8);
 text(s,'Output JSON',86,150,450,34,19,C.teal,true);
 text(s,'Prediction, confidence, model version, duration, timestamp, source file, row, and ETag.',86,198,450,100,19,C.ink,false);
 text(s,'Metadata store',86,322,450,34,19,C.teal,true);
 text(s,'Cosmos DB Free Tier target: 400 RU/s, partitioned by fileName. Table Storage is the documented fallback.',86,368,450,100,19,C.ink,false);
 text(s,'The Azure static site reads recent results from the Function endpoint. Configure CORS to the exact deployed origin.',86,500,450,75,17,C.muted,false);
 s.images.add({path:path.join(ROOT,'docs','screenshots','21_live_website.png'),alt:'Local Review Lens website with model metrics and a successful local API prediction',fit:'contain',position:{left:590,top:130,width:610,height:470}});
 text(s,'LOCAL PREVIEW  •  sample rows labelled',650,610,500,28,12,C.muted,true);
 note(s,'The screenshot shows the functioning local website and a real local API prediction. Sample table rows are labelled and do not claim Azure records. Publish the Blob static site after configuring its API URL; Azure deployment remains pending.');
}
// observability
{
 const s=base('Observability and alerting',9);
 bullets(s,['One explicitly provisioned workspace-based Application Insights resource and one Log Analytics workspace.','Daily ingestion cap: 0.2 GB. Include inference count and model latency; optionally record error rate.','Alert on elevated failures or p95 latency, with a low-volume email action group.','KQL views: inferences per hour, five slowest files, HTTP response or error distribution.'],84,150,1090,21,C.ink,88);
 text(s,'Live table names, alert firing, and query screenshots still need Azure validation.',84,555,1060,36,16,C.coral,true);
 note(s,'The repository includes example queries. The actual exporter schema may need small adjustments, and evidence must come from the live workspace.');
}
// pipeline security
{
 const s=base('CI/CD and identity security',10);
 text(s,'CI',100,145,300,32,15,C.teal,true);text(s,'Pinned dependencies → train → lint → API tests → container build → GHCR publish',100,190,1070,72,21,C.ink,false);
 text(s,'DEPLOY',100,305,300,32,15,C.teal,true);text(s,'GitHub OIDC → user-assigned managed identity → resource-group-scoped Contributor',100,350,1070,72,21,C.ink,false);
 text(s,'DEPLOY ORDER',100,475,260,28,14,C.teal,true);
 text(s,'1  Push to main → green CI → GHCR image.   2  Azure owner verifies region and runs infra/bootstrap.sh; creates the API app and configures Functions, Storage, Cosmos, and Event Grid.',100,510,1070,54,15,C.ink,false);
 text(s,'3  Set GitHub production OIDC secrets/variables → run deploy workflow → verify /version → publish web/ to $web. Details: docs/Azure_GitHub_Deployment_Guide.md',100,580,1070,54,15,C.muted,false);
 note(s,'GitHub receives an OIDC token. The repository holds no Azure password or client secret. The resource owner supplies data-plane roles and controls subscription costs.');
}
// budget
{
 const s=base('Cost controls and student constraints',11);
 text(s,'Project ceiling',90,145,360,32,14,C.teal,true);text(s,'$25',90,185,330,82,48,C.ink,true);
 text(s,'Indicative 15-day estimate',510,145,520,32,14,C.teal,true);text(s,'about $0–$3',510,185,540,82,38,C.ink,true);
 bullets(s,['Choose an allowed region that supports Flex Consumption, Container Apps, and Cosmos DB.','Keep API min replicas at zero and Log Analytics capped at 0.2 GB/day.','Tag resources; set budget alerts at 20%, 50%, and 80%.','After the defence, delete the resource group and verify no resources remain.'],90,335,1080,19,C.ink,74);
 text(s,'Estimate only; actual charges must come from Cost Management.',90,635,920,26,14,C.muted,false);
 note(s,'The $0–$3 range is the assignment brief estimate, not measured project spend.');
}
// completion
{
 const s=base('Completion path and evidence',12,true);
 text(s,'The software foundation is prepared. Cloud proof comes next.',78,120,1080,48,24,'#B7E3E5',true);
 bullets(s,['Captured locally: FastAPI Swagger documentation; the API returned a successful Positive prediction (0.878 confidence).','Still required: training/metrics screenshots, Docker image, GitHub CI, Azure resources and service evidence, telemetry/KQL/alert, and GitHub deployment.','Cost: the $0–$3 value is an estimate only. Add the actual Cost Management export after the 15-day run.','Cleanup: not performed because no Azure project resources have been deployed. After the defence, delete the project resource group and capture verification.'],82,220,1080,20,C.white,88);
 text(s,'Azure/GitHub runbook: docs/Azure_GitHub_Deployment_Guide.md  |  Evidence register: docs/evidence-checklist.md',82,610,1080,30,13,'#AFC0CA',false);
 note(s,'The screenshot register distinguishes local captures from cloud account evidence. Actual cost and cleanup remain pending until deployment and the demonstration period are complete.');
}

const draft=path.join(BUILD,'candidate.pptx');
await (await PresentationFile.exportPptx(ppt)).save(draft);
const { finalizePresentation } = await import(pathToFileURL(path.join(SKILL,'container_tools/artifact_tool_utils.mjs')).href);
const result=await finalizePresentation({
 workspaceDir:ROOT, candidatePath:draft, finalPath:FINAL,
 pythonExecutable:'C:/Users/karic/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',
 integrityValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_package_integrity.py'),
 layoutValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_layout_geometry.py'),
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-heading-fit'],
 explicitTotalSlideCount:12, requiredNativeTableOwnerSlides:[], requiredNativeChartOwnerSlides:[],
 fontPolicy:{basis:'design',families:['Arial']}, verifyArtifactToolImport:true,
 receiptPath:path.join(ROOT,'.validation','presentation.json')
});
console.log(JSON.stringify({out:OUT,result}));
await fs.copyFile(FINAL, OUT);
