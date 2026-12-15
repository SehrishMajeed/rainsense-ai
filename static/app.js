const $ = (selector) => document.querySelector(selector);
const sectionNames = {overview:"Research Overview",data:"Data Explorer",models:"Model Lab",prediction:"Prediction Studio",method:"Methodology and Sources"};
let testSamples = [];

document.querySelectorAll(".nav-link").forEach(button => button.addEventListener("click", () => {
  document.querySelectorAll(".nav-link,.page-section").forEach(element => element.classList.remove("active"));
  button.classList.add("active");
  const section = button.dataset.section;
  document.getElementById(section).classList.add("active");
  $("#page-title").textContent = sectionNames[section];
  window.scrollTo({top:0,behavior:"smooth"});
}));

$("#theme-button").addEventListener("click", () => {
  document.body.classList.toggle("light");
  $("#theme-button").innerHTML = document.body.classList.contains("light") ? '<i data-lucide="moon"></i>' : '<i data-lucide="sun"></i>';
  if (window.lucide) window.lucide.createIcons();
});

function stat(label,value){return `<div class="stat"><span>${label}</span><strong>${value}</strong></div>`;}

async function init(){
  const [dataset, evaluation, trends, testRows, modelInfo] = await Promise.all([
    fetch("/api/dataset").then(r=>r.json()),
    fetch("/api/evaluation").then(r=>r.json()),
    fetch("/api/annual-trends").then(r=>r.json()),
    fetch("/api/test-samples?limit=578").then(r=>r.json()),
    fetch("/api/models").then(r=>r.json())
  ]);
  testSamples = testRows;
  $("#dataset-stats").innerHTML=[
    stat("Usable samples",dataset.samples.toLocaleString()),
    stat("Date coverage",`${dataset.date_start.slice(0,4)}–${dataset.date_end.slice(0,4)}`),
    stat("Rain days",dataset.class_distribution.rain.toLocaleString()),
    stat("Station","PK000041640")
  ].join("");
  const source = dataset.provenance.source_url || "https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/PK000041640.dly";
  $("#provenance").innerHTML=`<p><strong>${dataset.provenance.station_name||"LAHORE CITY"}</strong><br>PK000041640<br><a href="${source}" target="_blank" rel="noopener">NOAA GHCN-Daily source</a></p><p>SHA-256<br><code>${dataset.provenance.raw_sha256||"Recorded in provenance"}</code></p>`;
  $("#quality").innerHTML=`<p><strong>${dataset.missing_values}</strong> missing eligible values</p><p><strong>${dataset.class_distribution.no_rain}</strong> no-rain samples</p><p><strong>${dataset.class_distribution.rain}</strong> rain samples</p>`;

  if (window.Chart) {
    const text = document.body.classList.contains("light") ? "#334155" : "#CBD5E1";
    const grid = document.body.classList.contains("light") ? "#CBD5E1" : "#263449";
    new Chart($("#trendChart"),{type:"bar",data:{labels:trends.map(r=>r.year),datasets:[{label:"Recorded precipitation (mm)",data:trends.map(r=>r.precipitation_mm),backgroundColor:"#38BDF8",borderRadius:3}]},options:{scales:{x:{ticks:{color:text,maxTicksLimit:12},grid:{color:grid}},y:{ticks:{color:text},grid:{color:grid}}},plugins:{legend:{labels:{color:text}}}}});
    new Chart($("#classChart"),{type:"doughnut",data:{labels:["No rain","Rain"],datasets:[{data:[dataset.class_distribution.no_rain,dataset.class_distribution.rain],backgroundColor:["#38BDF8","#2DD4BF"],borderWidth:0}]},options:{plugins:{legend:{labels:{color:text}}}}});
  }

  function renderSamples(){
    const filter=$("#outcome-filter").value;
    const rows=testSamples.filter(row=>(filter==="all"||(filter==="rain"?row.NEXT_DAY_RAIN===1:row.NEXT_DAY_RAIN===0))).slice(-50).reverse();
    $("#sampleRows").innerHTML=rows.map(row=>`<tr><td>${row.date}</td><td>${Number(row.TMAX).toFixed(1)}</td><td>${Number(row.TMIN).toFixed(1)}</td><td>${Number(row.PRCP).toFixed(1)}</td><td>${row.NEXT_DAY_RAIN?"Rain":"No rain"}</td></tr>`).join("");
  }
  renderSamples();
  $("#outcome-filter").addEventListener("change",renderSamples);

  const names=["Decision Tree","Gaussian Naive Bayes","Support Vector Machine","Multi-Layer Perceptron"];
  const modelKeys=["decision_tree","gaussian_nb","svm","mlp"];
  const testResults=modelKeys.map((key,index)=>({name:names[index],result:evaluation.models[key]}));
  $("#modelRows").innerHTML=testResults.map(({name,result})=>`<tr><td>${name}</td><td>${result.val_accuracy?result.val_accuracy.toFixed(4):"-"}</td><td>${result.val_precision.toFixed(4)}</td><td>${result.val_recall.toFixed(4)}</td><td>${result.val_f1.toFixed(4)}</td></tr>`).join("");

  if(window.Chart){
    const text=document.body.classList.contains("light")?"#334155":"#CBD5E1";
    const grid=document.body.classList.contains("light")?"#CBD5E1":"#263449";
    new Chart($("#metricChart"),{type:"radar",data:{labels:["Accuracy","Precision","Recall","F1"],datasets:testResults.map(({name,result},index)=>({label:name,data:[result.val_accuracy,result.val_precision,result.val_recall,result.val_f1],borderColor:["#38BDF8","#2DD4BF","#A78BFA","#FB7185"][index],backgroundColor:["rgba(56,189,248,.10)","rgba(45,212,191,.10)","rgba(167,139,250,.10)","rgba(251,113,133,.10)"][index],pointRadius:2}))},options:{scales:{r:{min:0,max:1,ticks:{color:text,backdropColor:"transparent"},pointLabels:{color:text},grid:{color:grid}}},plugins:{legend:{labels:{color:text}}}}});
  }
  const best=evaluation.best_model;
  $("#selected-model").innerHTML=`<p class="prediction-good">${best.name}</p><p>Selected by validation rainfall F1: <strong>${best.validation.val_f1.toFixed(4)}</strong></p><p>Test accuracy: ${best.test.test_accuracy.toFixed(4)}<br>Test precision: ${best.test.test_precision.toFixed(4)}<br>Test recall: ${best.test.test_recall.toFixed(4)}<br>Test F1: ${best.test.test_f1.toFixed(4)}</p>`;
  $("#confusion-grid").innerHTML=testResults.map(({name,result})=>{
    const matrix=result.val_confusion_matrix;
    return `<div class="confusion-card"><strong>${name}</strong><table><tbody><tr><td>${matrix[0][0]}</td><td>${matrix[0][1]}</td></tr><tr><td>${matrix[1][0]}</td><td>${matrix[1][1]}</td></tr></tbody></table><small>TN / FP<br>FN / TP (validation)</small></div>`;
  }).join("");

  $("#model-select").innerHTML=modelInfo.available.map(name=>`<option${name==="Gaussian Naive Bayes"?" selected":""}>${name}</option>`).join("");
  $("#historical-select").innerHTML='<option value="">Manual features</option>'+testSamples.map((row,index)=>`<option value="${index}">${row.date} — ${row.NEXT_DAY_RAIN?"Rain":"No rain"}</option>`).reverse().join("");

  const labels={TMAX:"Maximum temperature °C",TMIN:"Minimum temperature °C",TEMP_RANGE:"Temperature range °C",PRCP:"Precipitation mm",SEASON_SIN:"Seasonal sine",SEASON_COS:"Seasonal cosine"};
  const defaults={TMAX:32,TMIN:22,TEMP_RANGE:10,PRCP:0,SEASON_SIN:0,SEASON_COS:1};
  $("#feature-inputs").innerHTML=modelInfo.features.map(name=>`<label>${labels[name]}<input name="${name}" type="number" step="0.0001" value="${defaults[name]}" required></label>`).join("");

  $("#historical-select").addEventListener("change",event=>{
    if(event.target.value==="")return;
    const originalIndex=Number(event.target.value);
    const sample=testSamples[originalIndex];
    if(!sample)return;
    modelInfo.features.forEach(name=>{const input=document.querySelector(`[name="${name}"]`);if(input)input.value=Number(sample[name]).toFixed(4)});
  });

  $("#prediction-form").addEventListener("submit",async event=>{
    event.preventDefault();
    const model=$("#model-select").value;
    $("#prediction-result").innerHTML='<span class="empty-state">Running trained model…</span>';
    const testIndex=$("#historical-select").value;
    let response;
    if(testIndex!==""){
      response=await fetch("/api/predict-test",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({model,test_index:Number(testIndex)})});
    }else{
      const payload={model};
      new FormData(event.target).forEach((value,key)=>payload[key]=Number(value));
      response=await fetch("/api/predict",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
    }
    const data=await response.json();
    if(!response.ok){$("#prediction-result").innerHTML=`<p><strong>${data.error}</strong></p>`;return;}
    const recorded=Object.prototype.hasOwnProperty.call(data,"recorded_outcome")?`<p>Recorded outcome: <strong>${data.recorded_label}</strong><br>Date: ${data.date}</p>`:"";
    $("#prediction-result").innerHTML=`<p class="${data.prediction?"prediction-good":"prediction-dry"}">${data.label}</p><p><strong>${(data.rainfall_probability*100).toFixed(2)}%</strong> rainfall probability</p>${recorded}<small>${data.context}</small>`;
  });
  if(window.lucide)window.lucide.createIcons();
}

init();
