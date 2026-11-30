<script setup>
import {ref,computed,onMounted} from 'vue'
import {ElMessage,ElMessageBox} from 'element-plus'
import './style.css'
const labels={task:'开发任务',resource:'工具与技能',ai:'AI 协作记录',bug:'Bug 记录',doc:'文档与链接'}
const schema={task:['状态','验收条件'],resource:['类别','用途'],ai:['Prompt','AI回复','人工调整','最终结果'],bug:['状态','复现步骤','解决方案','验证结果'],doc:['正文','链接']}
const statuses=['未开始','进行中','已完成']
const projects=ref([]), project=ref(null), view=ref('overview'), selected=ref(0), tab=ref('task')
const modal=ref(''), form=ref({}), busy=ref(false), preview=ref(''), error=ref('')
const stages=computed(()=>project.value?.stages||[])
const current=computed(()=>stages.value[selected.value])
const records=computed(()=>stages.value.flatMap(st=>st.entries.map(r=>({...r,stage:st}))))
const counts=computed(()=>[stages.value.filter(s=>s.status==='已完成').length,records.value.filter(r=>r.kind==='task'&&r.fields.状态!=='已完成').length,records.value.filter(r=>r.kind==='ai').length])
const kind=computed(()=>view.value==='stage'?tab.value:view.value)
const visible=computed(()=>records.value.filter(r=>r.kind===kind.value&&(view.value!=='stage'||r.stage.id===current.value.id)))
async function api(path,method='GET',data){
 const res=await fetch('/api/'+path,{method,headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
 if(!res.ok){const d=await res.json();throw Error(typeof d.detail==='string'?d.detail:'请检查输入内容')}
 return res.json()
}
async function safe(fn){try{await fn()}catch(e){ElMessage.error(e.message);error.value=e.message}}
async function load(id){project.value=await api('projects/'+id);localStorage.setItem('last-project',id)}
async function init(){projects.value=await api('projects');const id=Number(localStorage.getItem('last-project'));await load(projects.value.find(p=>p.id===id)?.id||projects.value[0].id)}
onMounted(()=>safe(init))
function stage(i){selected.value=i;view.value='stage';tab.value='task'}
function open(type,row){
 error.value='';modal.value=type
 form.value=type==='project'?{name:'',goal:''}:{kind:kind.value,id:row?.id,stage:row?.stage.id||current.value.id,title:row?.title||'',fields:{...(kind.value==='resource'?{类别:'工具'}:kind.value==='bug'?{状态:'待修复'}:kind.value==='task'?{状态:'未开始'}:{}),...row?.fields}}
}
async function save(){
 const f=form.value
 if(!(modal.value==='project'?f.name:f.title)?.trim()){error.value='请填写名称';return}
 busy.value=true
 await safe(async()=>{
 if(modal.value==='project'){const p=await api('projects','POST',f);projects.value=await api('projects');await load(p.id);view.value='overview';selected.value=0}
 else {await api(f.id?'entries/'+f.id:'stages/'+f.stage+'/entries',f.id?'PUT':'POST',f);await load(project.value.id)}
 modal.value='';ElMessage.success('已保存到本地')
 });busy.value=false
}
async function remove(row){try{await ElMessageBox.confirm('删除「'+row.title+'」？','删除记录')}catch{return}
 await safe(async()=>{await api('entries/'+row.id,'DELETE');await load(project.value.id)})}
async function exportMd(){await safe(async()=>{const r=await fetch('/api/projects/'+project.value.id+'/markdown');if(!r.ok)throw Error('导出失败');preview.value=await r.text();modal.value='export'})}
function download(){const a=document.createElement('a');const url=URL.createObjectURL(new Blob([preview.value],{type:'text/markdown;charset=utf-8'}));a.href=url;a.download=project.value.name+'.md';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
async function changeStatus(v){await safe(async()=>{await api('stages/'+current.value.id,'PATCH',{status:v});await load(project.value.id)})}
</script>
<template>
<aside><div class="brand"><b>⌘</b> AI Dev Workspace</div><small>当前项目</small><el-select v-if="project" :model-value="project.id" @change="id=>safe(async()=>{await load(id);view='overview';selected=0})"><el-option v-for="p in projects" :key="p.id" :label="p.name" :value="p.id"/></el-select>
<button class="new" @click="open('project')">＋ 新建项目</button><small>工作区域</small><nav><button v-for="(label,key) in {overview:'项目总览',...labels}" :class="{active:view===key}" @click="view=key">{{label}}</button></nav><footer>●　单人本地工作区</footer></aside>
<main v-if="project"><header>工作区　 /　 {{project.name}} <button @click="exportMd">↓ 导出 Markdown</button></header>
<template v-if="view==='overview'"><small>PROJECT OVERVIEW</small><h1>{{project.name}}</h1><p>{{project.goal||'尚未填写项目目标'}}</p>
<section class="stats"><article v-for="(n,i) in counts"><small>{{['已完成阶段','待完成任务','AI 协作记录'][i]}}</small><strong>{{n}} <em>{{['/ 7','项','条'][i]}}</em></strong></article></section>
<h2>开发流程</h2><div class="flow"><button v-for="(s,i) in stages" @click="stage(i)"><span class="num">{{String(i+1).padStart(2,'0')}}</span><div><b>{{s.name}}</b><p>{{s.goal}}</p></div><div class="tags"><i v-for="r in s.entries.filter(x=>x.kind==='resource')">{{r.title}}</i></div><span class="badge" :data-state="s.status">{{s.status}}</span><span>›</span></button></div></template>
<template v-else><small>{{view==='stage'?'DEVELOPMENT STAGE':'PROJECT LIBRARY'}}</small><h1>{{view==='stage'?current.name:labels[kind]}}</h1>
<div v-if="view==='stage'"><p>{{current.goal}}</p><label>阶段状态　<el-select style="width:120px" :model-value="current.status" @change="changeStatus"><el-option v-for="s in statuses" :value="s"/></el-select></label>
<div class="tabs"><button v-for="(v,k) in labels" :class="{active:tab===k}" @click="tab=k">{{v}}</button></div></div>
<div class="bar"><h2>{{labels[kind]}} · {{visible.length}}</h2><el-button type="primary" @click="open('entry')">＋ 添加记录</el-button></div>
<article v-for="r in visible" class="record"><small>{{r.stage.name}}</small><h3>{{r.title}}</h3><div v-for="(v,k) in r.fields" v-show="v" class="field"><b>{{k}}</b><a v-if="k==='链接'" :href="v" target="_blank" rel="noopener">{{v}}</a><span v-else>{{v}}</span></div><div class="actions"><button @click="open('entry',r)">编辑</button><button @click="remove(r)">删除</button></div></article><el-empty v-if="!visible.length" description="尚无记录，点击「添加记录」开始填写"/></template></main><main v-else>{{error||'正在打开本地项目…'}}</main>
<el-dialog :model-value="!!modal" @close="modal=''" :title="modal==='project'?'新建项目':modal==='export'?'项目上下文预览':labels[form.kind]" width="min(580px,92vw)">
<pre v-if="modal==='export'">{{preview}}</pre><el-form label-position="top" v-else-if="modal==='project'"><el-form-item label="项目名称"><el-input maxlength="100" v-model="form.name"/></el-form-item><el-form-item label="项目目标"><el-input type="textarea" v-model="form.goal"/></el-form-item></el-form>
<el-form v-else-if="modal==='entry'" label-position="top"><el-form-item label="所属阶段"><el-select v-model="form.stage" :disabled="!!form.id"><el-option v-for="s in stages" :label="s.name" :value="s.id"/></el-select></el-form-item><el-form-item label="名称"><el-input maxlength="240" v-model="form.title"/></el-form-item>
<el-form-item v-for="k in schema[form.kind]" :label="k"><el-select v-if="k==='状态'||k==='类别'" v-model="form.fields[k]"><el-option v-for="v in k==='类别'?['工具','技能','技术栈']:form.kind==='bug'?['待修复','待验证','已关闭']:statuses" :value="v"/></el-select><el-input v-else type="textarea" :rows="2" v-model="form.fields[k]"/></el-form-item></el-form>
<p v-if="error" role="alert">{{error}}</p><template #footer><el-button @click="modal=''">关闭</el-button><el-button type="primary" :loading="busy" @click="modal==='export'?download():save()">{{modal==='export'?'下载 Markdown':'保存'}}</el-button></template></el-dialog>
</template>
