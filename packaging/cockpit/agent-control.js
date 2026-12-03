/* Public local journal only. Root pairing and durable grant belong to the agent. */
(() => {
  window.yofcAgentControl = ({invoke,action,getLanguage,getBusy}) => {
    const $=id=>document.getElementById(id),key='yofc.kura.local-switch-grant.v1';
    const uuid=/^(?!00000000-0000-0000-0000-000000000000$)[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/;
    const words={
      zh:{transportTitle:'网关中心连接地址',transportHelp:'停妥 Kura、Agent 和材料 socket。填写 HTTPS 地址可更换主机名，网关会核对原地址和新地址的 TLS 公钥。留空则只更改当前主机的端口。',transportEndpointLabel:'新 HTTPS 地址（可选）',transportEndpointInvalid:'请输入仅含主机名和可选端口的 HTTPS 地址。',transportRejected:'TLS 核对未通过，原连接地址保持。',transportRead:'读取端口与原操作',transportPortLabel:'新连接端口',transportConfirmLabel:'我已核对登记地址并停妥相关服务。',transportApply:'应用连接地址',transportFinish:'续接原端口配置',transportRegistered:'登记地址',transportSelected:'选定连接地址',transportPending:'待续接',transportConfigured:'已发布',transportUnconfigured:'尚未设置',transportUnknown:'待核实',bundleInspect:'读取原导入记录',bundleFinish:'续接原导入',finishConfirmLabel:'我已核对原操作号、登记指纹并已停服。',bundleTitle:'导入网关留存的历史身份包',bundleHelp:'读取本网关 /etc/kura-management-agent/legacy-identity.tar（root 所有，权限 0600）。请与中心登记信息核对后，在主机服务页停止历史 Agent。',bundleReview:'核对本机身份包',bundleConfirmLabel:'我已核对登记的网关、端点和证书指纹，并已停服。',bundleImport:'导入已核对的身份包',legacyReadInstalled:'读取已安装证书',legacyEndpointLabel:'已登记的中心 HTTPS 地址',legacyCaLabel:'公开 CA 证书',legacyCertLabel:'签回的网关证书',legacyReview:'核对签回证书',legacyConfirmLabel:'已核对指纹及登记信息，并已停止历史 Agent',legacyActivate:'导入已核对的证书',legacyInstalled:'已读回安装证书',legacyCsrTitle:'历史网关待签请求',legacyCsrDownload:'下载原公开 CSR',agentTitle:'网关本机权限',agentHelp:'此项管理当前主机已安装的 Kura 与独立 agent。授权后，本机 Kura 管理员可控制中心通道；通道仍保持关闭，须随后在 Kura 远程管理页明确开启。',
        agentRefresh:'读取本机身份与服务',agentGrant:'授权本机 Kura 控制开关',agentObserve:'核对原授权',agentComplete:'补全原授权记录',
        agentLegend:'确认本机权限',agentApproveLabel:'我同意让本机 Kura 管理员控制中心通道。授权会保留原身份、密钥和数据。',
        agentStopHelp:'授权需要本页生成的原停机回执。授权完成后，在本页单独确认激活；远程通道保持关闭。',
        idle:'先读取当前主机的身份。',ready:'本机身份已核实，所需服务已停止，可按已核定的维护编号授权。',running:'本机身份已核实。请审查维护状态并明确停机。',
        granted:'原授权已发布。确认激活后，可在 Kura 远程管理页控制通道。',pending:'原授权结果尚未闭环。保留原编号，仅核对状态或补全原记录；不会另建授权。',
        refused:'当前安装未通过完整核验。请保留原记录，完成原维护或恢复。',unknown:'本次结果尚未核实。原编号已保留，不会重发授权或改用新编号。',
        foreign:'保存的请求属于另一安装身份。本页已阻止查询和补全该请求，请回到原主机。',changed:'本机身份或源码在确认后发生变化。请重新核对并明确确认。',conflict:'本机已有另一个原授权编号。保存的请求已保留，请核对原记录。',
        storage:'本地公开请求记录无法可靠保存。已停止提交；可继续读取本机身份。',unsupported:'当前浏览器不能串行保护本地请求记录。请使用支持 Web Locks 的浏览器继续；读取仍可用。',
        unavailable:'无法核实本机原生 agent 或服务。请确认已安装支持本机权限管理的配对版本。',identity:'本机安装 ID',request:'原授权 ID',source:'当前源码指纹',services:'服务状态',connections:'连接',pid:'进程'},
      en:{transportTitle:'Gateway center connection address',transportHelp:'Stop Kura, the agent and enrollment sockets. Enter an HTTPS address to change the hostname. The gateway checks the TLS keys of both addresses. Leave it blank to change only the current host port.',transportEndpointLabel:'New HTTPS address (optional)',transportEndpointInvalid:'Enter an HTTPS address with only a hostname and optional port.',transportRejected:'TLS verification failed. The original connection address is still selected.',transportRead:'Read ports and original operation',transportPortLabel:'New connection port',transportConfirmLabel:'I checked the registered address and stopped the required services.',transportApply:'Apply connection address',transportFinish:'Finish original port configuration',transportRegistered:'Registered address',transportSelected:'Selected connection address',transportPending:'Pending',transportConfigured:'Published',transportUnconfigured:'Unconfigured',transportUnknown:'Unverified',bundleInspect:'Read original import record',bundleFinish:'Finish original import',finishConfirmLabel:'I verified the original operation and registered fingerprint and stopped the agent.',bundleTitle:'Import a retained gateway identity bundle',bundleHelp:'Review /etc/kura-management-agent/legacy-identity.tar on this gateway (root-owned, mode 0600). Match it to the center registration and stop the legacy agent on the host Services page.',bundleReview:'Review local identity bundle',bundleConfirmLabel:'I verified the registered gateway, endpoint and certificate fingerprint and stopped the agent.',bundleImport:'Import reviewed identity bundle',legacyReadInstalled:'Read installed certificate',legacyEndpointLabel:'Registered center HTTPS endpoint',legacyCaLabel:'Public CA certificate',legacyCertLabel:'Signed gateway certificate',legacyReview:'Review signed certificate',legacyConfirmLabel:'I verified the fingerprint and registration and stopped the legacy agent',legacyActivate:'Import reviewed certificate',legacyInstalled:'Installed certificate verified',legacyCsrTitle:'Pending legacy gateway request',legacyCsrDownload:'Download original public CSR',agentTitle:'Local gateway permission',agentHelp:'This manages Kura and the separate agent installed on this host. The grant lets local Kura administrators control the center channel. The channel stays off until explicitly enabled on the Kura remote management page.',
        agentRefresh:'Read local identity and services',agentGrant:'Authorize local Kura switch control',agentObserve:'Observe original grant',agentComplete:'Complete original grant records',
        agentLegend:'Confirm local permission',agentApproveLabel:'I authorize local Kura administrators to control the center channel. The original identity, keys and data are retained.',
        agentStopHelp:'Granting requires the original stop receipt from this page. After granting, activate separately here. The remote channel stays off.',
        idle:'Read the current host identity first.',ready:'The local identity is verified and the required services are stopped. Use the verified maintenance operation to grant access.',running:'The local identity is verified. Review maintenance state and explicitly stop the services.',
        granted:'The original grant is published. After you confirm activation, use the Kura remote management page to control the channel.',pending:'The original grant is unsettled. Keep its ID; observe or complete its original records. Another grant will not be created.',
        refused:'The installation did not pass full verification. Retain its records and complete the original maintenance or recovery.',unknown:'The outcome is unverified. Its original ID is retained; the grant will not be resent or replaced with a new ID.',
        foreign:'The saved request belongs to another installation. Query and completion are blocked here. Return to its original host.',changed:'The local identity or source changed after confirmation. Review it and explicitly confirm again.',conflict:'This host has a different original grant ID. The saved request is retained; inspect its original records.',
        storage:'The public local request journal cannot be saved reliably. Submission is blocked; local identity can still be read.',unsupported:'This browser cannot serialize the local request journal. Use a browser with Web Locks to proceed. Reading remains available.',
        unavailable:'The local native agent or services could not be verified. Install a paired version that supports local permission management.',identity:'Local installation ID',request:'Original grant ID',source:'Current source fingerprint',services:'Service states',connections:'connections',pid:'process'}
    };
    const maintenanceWords = {
      zh: {
        button:'审查本机维护状态', help:'读取当前身份、执行库和事务原记录。请在停机前审查。',
        reading:'正在读取本机原记录。', reviewed:'已读取本机维护状态。', unknown:'无法核实本机维护状态。',
        partial:'执行库未核实，请重新审查。',
        blocked:'当前状态不允许停机。请核对远程决定、执行库、事务和服务状态。',
        stopLegend:'确认维护停机', stopLabel:'我已核对审查结果，同意停止当前运行的网关服务（必选）。',
        stop:'写入维护记录并停机', observe:'核对原维护', activate:'激活原网关服务',
        verifyStop:'核定原停机结果', verifyActivation:'核定原启动结果',
        STOPPED:'原停机回执已核实', ACTIVATED:'原网关服务已激活',
        UNKNOWN:'结果未核实，请按原号核对。', changedUnits:'原停机回执仍在，当前服务状态或启动现场已变化。',
        noOperation:'当前没有待处理的维护操作。', verifying:'正在核对原维护记录。',
        remote:'远程通道决定', on:'开启', off:'关闭', noDecision:'无已发布决定', gateway:'已登记网关',
        unbound:'未绑定', generation:'绑定代际', certificate:'叶证书 SHA-256', executions:'执行库',
        none:'无执行记录', transactions:'事务原记录', absent:'无记录',
        sourceUpdate:'源码换版', peerAuthorization:'本机 Kura 授权', materialAuthorization:'材料读取授权',
        switchAuthorization:'开关授权', transport:'连接端口', retainedRemoval:'保留移除',
        enrollment:'首次绑定', renewal:'证书续期', remoteSwitch:'远程开关', remoteRecovery:'远程开关恢复',
        firewallBootRestore:'防火墙开机恢复', network:'网络', firewall:'防火墙', recovery:'恢复',
        networkManager:'NetworkManager 协调事务', nmOwnership:'NetworkManager 接管与模板',
        'ordinary-boot':'普通启动', 'system-control':'系统控制'
      },
      en: {
        button:'Review local maintenance state', help:'Read the current identity, execution journal and transaction records before stopping services.',
        reading:'Reading local records.', reviewed:'Local maintenance state has been read.', unknown:'Local maintenance state could not be verified.',
        partial:'The execution journal could not be verified. Review the maintenance state again.',
        blocked:'The current state does not allow a stop. Check the remote decision, executions, transactions and services.',
        stopLegend:'Confirm maintenance stop', stopLabel:'I reviewed the status and agree to stop the running gateway services (required).',
        stop:'Record maintenance and stop services', observe:'Observe original maintenance', activate:'Activate original gateway services',
        verifyStop:'Verify original stop', verifyActivation:'Verify original activation',
        STOPPED:'Original stop receipt verified', ACTIVATED:'Original gateway services activated',
        UNKNOWN:'The outcome is unverified. Observe the original operation.', changedUnits:'The original stop receipt remains. The services or the boot context have changed.',
        noOperation:'There is no outstanding maintenance operation.', verifying:'Checking the original maintenance record.',
        remote:'Remote channel decision', on:'Enabled', off:'Disabled', noDecision:'No published decision', gateway:'Registered gateway',
        unbound:'Unbound', generation:'Binding generation', certificate:'Leaf certificate SHA-256', executions:'Execution journal',
        none:'No executions', transactions:'Transaction records', absent:'No record',
        sourceUpdate:'Source update', peerAuthorization:'Local Kura authorization', materialAuthorization:'Enrollment material authorization',
        switchAuthorization:'Remote switch authorization', transport:'Connection port', retainedRemoval:'Retained removal',
        enrollment:'First binding', renewal:'Certificate renewal', remoteSwitch:'Remote switch', remoteRecovery:'Remote switch recovery',
        firewallBootRestore:'Firewall boot restore', network:'Networking', firewall:'Firewall', recovery:'Recovery',
        networkManager:'NetworkManager coordination', nmOwnership:'NetworkManager handover and template',
        'ordinary-boot':'Ordinary boot', 'system-control':'System control'
      }
    };
    let maintenance = null;
    let maintenanceNotice = '';
    let maintenanceDigest = null;
    let maintenanceOperation = null;
    let operationNotice = '';
    let saved=null,broken=false,unsupported=false,current=null,notice='idle';
    const text=id=>words[getLanguage()][id];
    function decode(raw) {
      const v=JSON.parse(raw);
      if(!v || Object.keys(v).sort().join(',')!=='initializationId,requestId,schemaVersion,step' || v.schemaVersion!==1 || !uuid.test(v.initializationId) || !uuid.test(v.requestId) ||
          !['REQUESTED','COMPLETE_REQUESTED','OBSERVED','APPLIED'].includes(v.step))throw new Error('storage');
      return v;
    }
    try{const raw=localStorage.getItem(key);if(raw)saved=decode(raw);}catch{broken=true;notice='storage';}
    function persist(value) {
      try{
        const raw=JSON.stringify(value);localStorage.setItem(key,raw);
        if(localStorage.getItem(key)!==raw)throw new Error('storage');
        saved=decode(raw);
      }catch{broken=true;throw new Error('storage');}
    }
    function local() {return current && (!saved || current.initializationId===saved.initializationId);}
    function matching() {return local() && (!saved || !current.requestId || current.requestId===saved.requestId);}
    function stoppedForMaintenance() {
      return maintenanceOperation?.state === 'STOPPED' && maintenanceOperation.currentStopped
        && current?.initializationId === maintenanceOperation.initializationId;
    }
    function operationArgs(operation) {
      return ['--operation', operation.operationId, '--initialization', operation.initializationId];
    }
    const transportKey=key+'.transport';
    let transport=null;
    let transportUnverified=false;
    let savedTransport=null;
    let reviewed=null;
    let managedCsr=null;
    let reviewedBundle=null;
    let managedBundle=null;
    let pendingImport=null;
    const bundleLabels={
      zh:{help:'核对网关、登记指纹和本机运行状态，再确认停机。导入完成后可单独启动 Agent。',confirm:'我已核对登记信息，同意停止当前 Agent（必选）。',stop:'确认并停止 Agent',start:'启动 Agent',
        cannotStop:'当前状态不允许停机', remote:'远程通道',off:'关闭',on:'开启',runs:'执行记录',transactions:'事务已核定',noRuns:'无',missing:'未核定',stopChanged:'当前停机状态未核实',
        STOPPED:'原停机回执已核实',IMPORTED:'身份导入完成',IMPORT_PENDING:'导入待同号续接',ACTIVATED:'Agent 已启动',UNKNOWN:'结果未核实，请按原号核对'},
      en:{help:'Review the gateway, registered fingerprint and local state before confirming the stop. Start the agent separately after import.',confirm:'I verified the registration and approve stopping this agent (required).',stop:'Confirm and stop agent',start:'Start agent',
        cannotStop:'The current state does not permit a stop',remote:'Remote channel',off:'off',on:'on',runs:'Execution journal',transactions:'Transactions verified',noRuns:'empty',missing:'unverified',stopChanged:'The current stopped state could not be verified',
        STOPPED:'Original stop verified',IMPORTED:'Identity imported',IMPORT_PENDING:'Resume the original import',ACTIVATED:'Agent started',UNKNOWN:'Outcome unverified. Inspect the original operation.'}
    };
    const csrLabels={
      zh:{legend:'确认维护停机',confirm:'我已核对登记指纹，同意停止当前 Agent（必选）。',stop:'确认并停止 Agent',
        observe:'读取原维护记录',apply:'导入签回证书',finish:'续接原导入',start:'启动 Agent',none:'当前没有历史 CSR 维护记录。'},
      en:{legend:'Confirm the maintenance stop',confirm:'I verified the registered fingerprint and approve stopping this agent (required).',stop:'Confirm and stop agent',
        observe:'Read original maintenance',apply:'Import signed certificate',finish:'Finish original import',start:'Start agent',none:'There is no original CSR maintenance record.'}
    };
    function buttons() {
      const configurable=['UNCONFIGURED','CONFIGURED'].includes(transport?.state) && transport.allStopped && !transportUnverified;
      const pending=transport?.state==='PENDING' && transport.allStopped && !transportUnverified;
      const hasEndpoint=$('transportEndpoint').value!=='';
      $('transportEndpoint').disabled=getBusy() || !configurable;
      $('transportPort').disabled=getBusy() || !configurable || hasEndpoint;
      $('transportPort').required=!hasEndpoint;
      $('transportConfirm').disabled=getBusy() || !(configurable || pending);
      $('transportApply').disabled=getBusy() || !configurable || !$('transportConfirm').checked;
      $('transportFinish').disabled=getBusy() || !pending || !$('transportConfirm').checked;
      $('finishConfirm').disabled=getBusy() || !pendingImport;
      $('bundleFinish').disabled=getBusy() || !pendingImport || !$('finishConfirm').checked;
      $('bundleStopFields').disabled=getBusy() || !reviewedBundle?.canStop;
      $('bundleImport').disabled=getBusy() || managedBundle?.state!=='STOPPED' || !managedBundle.currentStopped;
      $('bundleStart').disabled=getBusy() || managedBundle?.state!=='IMPORTED' || !managedBundle.currentStopped;
      $('legacyStopFields').disabled=getBusy() || !reviewed?.canStop || Boolean(managedCsr);
      $('legacyActivate').disabled=getBusy() || !reviewed || managedCsr?.state!=='STOPPED' || !managedCsr.currentStopped;
      $('legacyFinish').disabled=getBusy() || managedCsr?.state!=='IMPORT_PENDING' || !managedCsr.currentStopped;
      $('legacyStart').disabled=getBusy() || managedCsr?.state!=='IMPORTED' || !managedCsr.currentStopped;
      const idle=!getBusy(),same=matching(),stopped=stoppedForMaintenance();
      const canGrant=idle && !broken && !unsupported && !saved && same && current.permission==='NONE' && current.readiness==='READY' && stopped;
      $('agentRefresh').disabled=!idle;
      $('maintenanceReview').disabled=!idle;
      $('gatewayStopFields').disabled=!idle || !maintenanceDigest;
      $('gatewayMaintenanceObserve').disabled=!idle;
      $('gatewayMaintenanceActivate').disabled=!idle || !stopped || current.readiness!=='READY'
        || (maintenanceOperation.authorizationId !== null && current.permission!=='GRANTED');
      for (const [id, capability] of [['gatewayMaintenanceVerifyStop', 'canVerifyStop'],
                                      ['gatewayMaintenanceVerifyActivation', 'canVerifyActivation']]) {
        const verify = $(id);
        verify.hidden = !canVerifyMaintenance(capability);
        verify.disabled = !idle || verify.hidden;
      }
      $('agentApprove').disabled=!canGrant;$('agentGrant').disabled=!canGrant;
      $('agentObserve').disabled=!idle || broken || !same || !(saved || current?.requestId);
      $('agentComplete').disabled=!idle || broken || unsupported || !same || !saved || current.permission!=='PENDING'
        || current.requestId!==saved.requestId || !stopped || maintenanceOperation.authorizationId!==saved.requestId;
    }
    function render() {
      for(const id of ['transportTitle','transportHelp','transportRead','transportPortLabel','transportEndpointLabel','transportConfirmLabel','transportApply','transportFinish','bundleInspect','bundleFinish','finishConfirmLabel','bundleTitle','bundleHelp','bundleReview','bundleConfirmLabel','bundleImport','legacyReadInstalled','legacyEndpointLabel','legacyCaLabel','legacyCertLabel','legacyReview','legacyConfirmLabel','legacyActivate','legacyCsrTitle','legacyCsrDownload','agentTitle','agentHelp','agentRefresh','agentGrant','agentObserve','agentComplete','agentLegend','agentApproveLabel','agentStopHelp'])$(id).textContent=text(id);
      const bundle=bundleLabels[getLanguage()];
      $('bundleHelp').textContent=bundle.help;
      $('bundleConfirmLabel').textContent=bundle.confirm;
      $('bundleStop').textContent=bundle.stop;
      $('bundleStart').textContent=bundle.start;
      const csr=csrLabels[getLanguage()];
      for (const [element,key] of Object.entries({legacyStopLegend:'legend',legacyConfirmLabel:'confirm',legacyStop:'stop',
        legacyObserve:'observe',legacyActivate:'apply',legacyFinish:'finish',legacyStart:'start'})) $(element).textContent=csr[key];
      $('agentResult').textContent=text(broken?'storage':current && !local()?'foreign':current && !matching()?'conflict':unsupported?'unsupported':notice);
      const details=[];
      if(current)details.push(text('identity')+': '+current.initializationId,text('source')+': '+current.sourceManifestSha256);
      if(saved)details.push(text('request')+': '+saved.requestId);
      else if(current?.requestId)details.push(text('request')+': '+current.requestId);
      $('agentIdentity').textContent=details.join('\n');
      $('agentServices').textContent=current ? text('services')+'\n'+current.services.map(row=>
        `${row.unit}: ${row.state}${row.pid===null?'':` · ${text('pid')} ${row.pid}`}${row.connections===null?'':` · ${text('connections')} ${row.connections}`}`).join('\n') : '';
      renderMaintenance();
      buttons();
    }
    function renderMaintenance() {
      const label = maintenanceWords[getLanguage()];
      $('maintenanceReview').textContent = label.button;
      $('agentMaintenanceHelp').textContent = label.help;
      $('maintenanceStatus').textContent = maintenanceNotice ? label[maintenanceNotice] : '';
      $('gatewayStopLegend').textContent = label.stopLegend;
      $('gatewayStopLabel').textContent = label.stopLabel;
      $('gatewayStop').textContent = label.stop;
      $('gatewayMaintenanceObserve').textContent = label.observe;
      $('gatewayMaintenanceVerifyStop').textContent = label.verifyStop;
      $('gatewayMaintenanceActivate').textContent = label.activate;
      $('gatewayMaintenanceVerifyActivation').textContent = label.verifyActivation;
      const state = maintenanceOperation?.state === 'STOPPED' && !maintenanceOperation.currentStopped
        ? 'changedUnits' : maintenanceOperation?.state;
      $('gatewayMaintenanceResult').textContent = [
        label[operationNotice || state] || '', maintenanceOperation?.operationId || ''
      ].filter(Boolean).join(' · ');
      $('maintenanceDetails').hidden = maintenance === null;
      if (maintenance === null) {
        $('maintenanceDetails').textContent = '';
        return;
      }
      const {identity, remoteEnabled, executions, transactions} = maintenance;
      const decision = remoteEnabled === null ? label.noDecision : remoteEnabled ? label.on : label.off;
      const details = [`${label.gateway} · ${identity ? identity.gatewayId : label.unbound}`];
      if (identity) details.push(`${label.generation} · ${identity.bindingGeneration}`,
                                 `${label.certificate} · ${identity.certificateSha256}`);
      details.push(`${label.remote} · ${decision}`, '', label.executions);
      const counts = executions && Object.entries(executions).sort();
      if (!counts) details.push(label.partial);
      else if (counts.length) details.push(...counts.map(([state, count]) => `${state} · ${count}`));
      else details.push(label.none);
      details.push('', label.transactions, ...Object.entries(transactions).map(([domain, state]) =>
        `${label[domain] || domain} · ${state === 'ABSENT' ? label.absent : state}`));
      $('maintenanceDetails').textContent = details.join('\n');
    }
    async function refresh() {
      const previous=current;current=null;
      maintenance = null;
      maintenanceDigest = null;
      maintenanceNotice = '';
      operationNotice = '';
      $('gatewayStopConfirm').checked = false;
      const value=await invoke('agent-overview',[]);
      if(value.schemaVersion!==1 || !uuid.test(value.initializationId) || !Array.isArray(value.services) || typeof value.allStopped!=='boolean' ||
          !['NONE','PENDING','GRANTED'].includes(value.permission) || !['READY','REFUSED'].includes(value.readiness))throw new Error('unavailable');
      current=value;
      const active = await invoke('agent-maintenance-active', []);
      if (active !== null) readMaintenanceOperation(active);
      else if (maintenanceOperation?.initializationId !== value.initializationId) maintenanceOperation = null;
      else if (maintenanceOperation.state === 'STOPPED') {
        readMaintenanceOperation(await invoke('agent-maintenance-status', operationArgs(maintenanceOperation)),
          maintenanceOperation.operationId);
      }
      if(previous && (previous.initializationId!==value.initializationId || previous.sourceManifestSha256!==value.sourceManifestSha256))$('agentApprove').checked=false;
      notice=value.permission==='PENDING'?'pending':value.readiness!=='READY'?'refused':value.permission==='GRANTED'?'granted':saved?'unknown':value.allStopped?'ready':'running';
    }
    function readMaintenanceOperation(value, expected) {
      if (!value || !uuid.test(value.operationId) || value.initializationId !== current?.initializationId
          || (expected && expected !== value.operationId) || !['STOPPED','UNKNOWN','ACTIVATED'].includes(value.state)
          || (value.canVerifyStop !== undefined && typeof value.canVerifyStop !== 'boolean')
          || (value.canVerifyActivation !== undefined && typeof value.canVerifyActivation !== 'boolean')
          || typeof value.currentStopped !== 'boolean' || (value.authorizationId !== null && !uuid.test(value.authorizationId))) {
        throw new Error('changed');
      }
      maintenanceOperation = value;
    }
    async function run(fn) {
      await action(async()=>{
        try{await fn();}
        catch(error){notice=['storage','unsupported','changed'].includes(error?.message)?error.message:saved?'unknown':'unavailable';if(notice==='storage')broken=true;if(notice==='unsupported')unsupported=true;}
        finally{render();}
      });
    }
    async function exclusive(fn) {
      if(!navigator.locks?.request)throw new Error('unsupported');
      await navigator.locks.request(key,async()=>{
        let latest;
        try{const raw=localStorage.getItem(key);latest=raw?decode(raw):null;}catch{throw new Error('storage');}
        if(JSON.stringify(latest)!==JSON.stringify(saved)){
          if(latest && (!saved || latest.initializationId===saved.initializationId && latest.requestId===saved.requestId)){
            saved=latest;await refresh();return;
          }
          throw new Error('storage');
        }
        await fn();
      });
    }
    function accept(value) {
      if(value.schemaVersion!==1 || value.requestId!==saved.requestId || !['UNKNOWN','APPLIED'].includes(value.state) || value.replayed!==false)throw new Error('unavailable');
      if(value.state==='APPLIED')persist({...saved,step:'APPLIED'});
      notice=value.state==='APPLIED' && value.currentReadiness==='READY'?'granted':'pending';
    }
    const args=()=>['--operation',saved.requestId,'--initialization',saved.initializationId];
    function showTransport(record) {
      transport=record;
      savedTransport=JSON.parse(localStorage.getItem(transportKey) || 'null');
      const currentPort=Number(new URL(record.endpoint).port || '443');
      const originalRequestMatches=savedTransport?.requestId===record.requestId;
      const previousRemains=savedTransport && record.state!=='PENDING' &&
        record.requestId===(savedTransport.previousRequestId ?? null);
      transportUnverified=Boolean(savedTransport && (savedTransport.initializationId!==record.initializationId ||
        savedTransport.originalEndpoint!==record.originalEndpoint ||
        (!originalRequestMatches && !previousRemains) || (originalRequestMatches && (savedTransport.endpoint
          ? new URL(record.endpoint).origin!==savedTransport.endpoint : currentPort!==savedTransport.port))));
      if(originalRequestMatches && record.state==='CONFIGURED' && !transportUnverified){
        localStorage.removeItem(transportKey);
        savedTransport=null;
      }
      if(savedTransport && previousRemains && !transportUnverified){
        $('transportEndpoint').value=savedTransport.endpoint || '';
        if(!savedTransport.endpoint) $('transportPort').value=String(savedTransport.port);
      }
      const state=(transportUnverified || savedTransport && previousRemains)?'transportUnknown':{
        PENDING:'transportPending', CONFIGURED:'transportConfigured', UNCONFIGURED:'transportUnconfigured'
      }[record.state];
      $('transportResult').textContent=text('transportRegistered')+' '+record.originalEndpoint+' · '+
        text('transportSelected')+' '+record.endpoint+' · '+text(state)+
        (record.requestId?' · '+record.requestId:'')+(savedTransport && !originalRequestMatches?' · '+savedTransport.requestId:'');
      $('transportConfirm').checked=false;
      buttons();
    }
    $('transportRead').addEventListener('click',()=>action(async()=>{
      transport=null;
      $('transportResult').textContent='';
      showTransport(await invoke('agent-transport-inspect',[]));
    }));
    $('transportConfirm').addEventListener('change',buttons);
    $('transportPort').addEventListener('input',()=>{$('transportConfirm').checked=false;buttons();});
    $('transportEndpoint').addEventListener('input',event=>{
      event.target.setCustomValidity('');
      $('transportConfirm').checked=false;
      buttons();
    });
    function selectedEndpoint(){
      const input=$('transportEndpoint');
      if(!input.value)return null;
      try{
        const url=new URL(input.value);
        if(!/^https:\/\//i.test(input.value) || url.protocol!=='https:' || !url.hostname ||
            url.pathname!=='/' || /[@?#\\\s]/.test(input.value) || url.port==='0')throw new Error('address');
        return url.origin;
      }catch(error){
        input.setCustomValidity(text('transportEndpointInvalid'));
        input.reportValidity();
        return null;
      }
    }
    async function changeTransport(finish) {
      const reviewed=transport;
      const port=$('transportPort').valueAsNumber;
      const endpoint=finish?null:selectedEndpoint();
      if(!finish && $('transportEndpoint').value && !endpoint)return;
      if(!reviewed || !$('transportConfirm').checked || !navigator.locks?.request)return;
      await navigator.locks.request(transportKey,async()=>{
        const fresh=await invoke('agent-transport-inspect',[]);
        showTransport(fresh);
        if(!fresh.allStopped || fresh.initializationId!==reviewed.initializationId || fresh.state!==reviewed.state ||
            fresh.requestId!==reviewed.requestId || fresh.originalEndpoint!==reviewed.originalEndpoint ||
            fresh.endpoint!==reviewed.endpoint)
          throw new Error('changed');
        const operation=finish?fresh.requestId:savedTransport?.requestId || crypto.randomUUID();
        const args=['--initialization',fresh.initializationId,'--operation',operation];
        if(!finish){
          if(transportUnverified || !['UNCONFIGURED','CONFIGURED'].includes(fresh.state))throw new Error('unavailable');
          const current=new URL(fresh.endpoint);
          if(endpoint ? endpoint===current.origin : !Number.isInteger(port) || port<1 || port>65535 ||
              port===Number(current.port || '443'))throw new Error('unavailable');
          if(savedTransport && (endpoint ? savedTransport.endpoint!==endpoint
              : savedTransport.endpoint || savedTransport.port!==port))throw new Error('unavailable');
          localStorage.setItem(transportKey,JSON.stringify({initializationId:fresh.initializationId,requestId:operation,
            originalEndpoint:fresh.originalEndpoint,previousRequestId:fresh.requestId,...(endpoint?{endpoint}:{port})}));
          args.push(...(endpoint?['--transport-endpoint',endpoint]:['--port',String(port)]));
          if(fresh.requestId) args.push('--previous-transport',fresh.requestId);
        }else if(fresh.state!=='PENDING' || transportUnverified)throw new Error('unavailable');
        transport=null;
        const record=await invoke(finish?'agent-transport-complete':'agent-transport-configure',args);
        if(!finish && record.rejectedRequestId===operation && record.initializationId===fresh.initializationId &&
            record.rejection==='TLS_AUTHORITY_UNVERIFIED'){
          localStorage.removeItem(transportKey);
          showTransport(record);
          $('transportResult').textContent+=' · '+text('transportRejected');
          return;
        }
        if(record.requestId!==operation || record.initializationId!==fresh.initializationId)
          throw new Error('changed');
        showTransport(record);
      });
    }
    $('transportForm').addEventListener('submit',event=>{
      event.preventDefault();
      if(!$('transportApply').disabled)action(()=>changeTransport(false));
    });
    $('transportFinish').addEventListener('click',()=>{
      if(!$('transportFinish').disabled)action(()=>changeTransport(true));
    });
    function resetReview() {
      reviewed=null;
      $('legacyConfirm').checked=false;
      $('legacyCsrResult').textContent='';
      buttons();
    }
    for (const id of ['legacyEndpoint','legacyCa','legacyCert']) $(id).addEventListener('input',resetReview);
    $('legacyConfirm').addEventListener('change',buttons);
    function clearBundle() {
      managedBundle=null;
      pendingImport=null;
      $('finishConfirm').checked=false;
      reviewedBundle=null;
      $('bundleConfirm').checked=false;
      $('bundleResult').textContent='';
      buttons();
    }
    $('bundleConfirm').addEventListener('change',buttons);
    $('finishConfirm').addEventListener('change',buttons);
    function showImport(record) {
      $('bundleResult').textContent=record.gatewayId+' · '+record.endpoint+' · '+record.operationId+' · '+record.state+' · SHA-256 '+record.fingerprint;
    }
    function describeLegacyRecord(record) {
      const label=bundleLabels[getLanguage()];
      const stopChanged=['STOPPED','IMPORT_PENDING','IMPORTED'].includes(record.state) && !record.currentStopped;
      return [label[record.state],record.bundle.gatewayId,record.bundle.endpoint,record.operationId,
        record.importOperationId,'SHA-256 '+record.bundle.fingerprint,stopChanged?label.stopChanged:null].filter(Boolean).join(' · ');
    }
    function describeLegacyReview({bundle,remoteEnabled,executions,transactionsSettled,canStop}) {
      const label=bundleLabels[getLanguage()];
      const counts=executions===null?label.missing:
        Object.entries(executions).map(([state,count])=>`${state} ${count}`).join(', ')||label.noRuns;
      return [bundle.gatewayId,bundle.endpoint,'SHA-256 '+bundle.fingerprint,
        'CA SHA-256 '+bundle.caFingerprint,label.remote+' '+(remoteEnabled===null?label.missing:remoteEnabled?label.on:label.off),
        label.runs+' '+counts,transactionsSettled?label.transactions:label.missing,
        canStop?null:label.cannotStop].filter(Boolean).join(' · ');
    }
    function showManagedBundle(record) {
      if (record.bundle.csrSha256) { showManagedCsr(record); return; }
      managedBundle=record;
      if (record.state==='IMPORT_PENDING' && record.currentStopped) pendingImport=record.operationId;
      $('bundleResult').textContent=describeLegacyRecord(record);
      buttons();
    }
    $('bundleInspect').addEventListener('click',()=>action(async()=>{
      clearBundle();
      let value;
      try { value=await invoke('agent-bundle-maintenance',[]); } catch { /* Read the original import receipt below. */ }
      if (value?.active) { showManagedBundle(value.active); return; }
      const record=await invoke('agent-bundle-inspect',[]);
      if (record.state==='PENDING') pendingImport=record.operationId;
      showImport(record);
    }));
    $('bundleFinish').addEventListener('click',()=>action(async()=>{
      if (!pendingImport || !$('finishConfirm').checked) return;
      const operation=pendingImport;
      const managed=Boolean(managedBundle);
      clearBundle();
      const value=await invoke(managed?'agent-bundle-maintenance-finish':'agent-bundle-finish',['--operation',operation]);
      if (managed) showManagedBundle(value); else showImport(value);
    }));
    $('bundleReview').addEventListener('click',()=>action(async()=>{
      clearBundle();
      const value=await invoke('agent-bundle-maintenance',[]);
      if (value.active) { showManagedBundle(value.active); return; }
      reviewedBundle=value.review;
      $('bundleResult').textContent=describeLegacyReview(value.review);
    }));
    $('bundleStopForm').addEventListener('submit',event=>{
      event.preventDefault();
      if (!reviewedBundle?.canStop || !$('bundleConfirm').checked) return;
      const digest=reviewedBundle.reviewSha256;
      const operation=crypto.randomUUID();
      action(async()=>{
        clearBundle();
        showManagedBundle(await invoke('agent-bundle-maintenance-stop',['--operation',operation,'--review',digest]));
      });
    });
    $('bundleImport').addEventListener('click',()=>action(async()=>{
      if (managedBundle?.state!=='STOPPED' || !managedBundle.currentStopped) return;
      const operation=managedBundle.operationId;
      clearBundle();
      showManagedBundle(await invoke('agent-bundle-import',['--operation',operation]));
    }));
    $('bundleStart').addEventListener('click',()=>action(async()=>{
      if (managedBundle?.state!=='IMPORTED' || !managedBundle.currentStopped) return;
      const operation=managedBundle.operationId;
      clearBundle();
      showManagedBundle(await invoke('agent-bundle-maintenance-activate',['--operation',operation]));
    }));
    $('legacyReadInstalled').addEventListener('click',()=>action(async()=>{
      resetReview();
      const value=await invoke('agent-legacy-installed',[]);
      $('legacyCsrResult').textContent=value.gatewayId+' · '+value.endpoint+' · SHA-256 '+value.fingerprint;
    }));
    function showManagedCsr(record) {
      managedCsr=record?.bundle.csrSha256?record:null;
      $('legacyCsrResult').textContent=managedCsr?describeLegacyRecord(record):csrLabels[getLanguage()].none;
      buttons();
    }
    $('legacyReview').addEventListener('click',()=>action(async()=>{
      resetReview();
      const original=await invoke('agent-legacy-csr',[]);
      const ca=$('legacyCa').files[0], cert=$('legacyCert').files[0];
      if (!ca || !cert || ca.size>65536 || cert.size>65536) throw new Error('certificate');
      const payload={endpoint:$('legacyEndpoint').value.trim(),csrSha256:original.csrSha256,
        caPem:await ca.text(),certPem:await cert.text()};
      const value=await invoke('agent-legacy-review',[],payload);
      if (value.active) {
        if (value.active.state==='STOPPED' && value.active.bundle.csrSha256) reviewed={payload};
        showManagedCsr(value.active);
        return;
      }
      const {canStop,reviewSha256}=value.review;
      reviewed={payload,canStop,reviewSha256};
      $('legacyCsrResult').textContent=describeLegacyReview(value.review);
    }));
    $('legacyStopForm').addEventListener('submit',event=>{
      event.preventDefault();
      if (!reviewed?.canStop || managedCsr || !$('legacyConfirm').checked) return;
      const {payload,reviewSha256}=reviewed;
      const operation=crypto.randomUUID();
      action(async()=>{
        resetReview();
        const record=await invoke('agent-legacy-stop',['--operation',operation,'--review',reviewSha256],payload);
        if (record.state==='STOPPED') reviewed={payload};
        showManagedCsr(record);
      });
    });
    $('legacyObserve').addEventListener('click',()=>action(async()=>{
      resetReview();
      showManagedCsr(await invoke('agent-legacy-observe',[]));
    }));
    $('legacyActivate').addEventListener('click',()=>action(async()=>{
      if (!reviewed || managedCsr?.state!=='STOPPED' || !managedCsr.currentStopped) return;
      const {payload}=reviewed;
      const {operationId}=managedCsr;
      resetReview();
      showManagedCsr(await invoke('agent-legacy-activate',['--operation',operationId],payload));
    }));
    $('legacyFinish').addEventListener('click',()=>action(async()=>{
      if (managedCsr?.state!=='IMPORT_PENDING' || !managedCsr.currentStopped) return;
      showManagedCsr(await invoke('agent-legacy-finish',['--operation',managedCsr.operationId]));
    }));
    $('legacyStart').addEventListener('click',()=>action(async()=>{
      if (managedCsr?.state!=='IMPORTED' || !managedCsr.currentStopped) return;
      showManagedCsr(await invoke('agent-legacy-start',['--operation',managedCsr.operationId]));
    }));
    $('legacyCsrDownload').addEventListener('click',()=>action(async()=>{
      resetReview();
      const result=await invoke('agent-legacy-csr',[]);
      const link=document.createElement('a');
      const url=URL.createObjectURL(new Blob([result.csrPem],{type:'application/pkcs10'}));
      link.href=url;
      link.download=result.gatewayId+'.csr';
      link.click();
      setTimeout(()=>URL.revokeObjectURL(url),1000);
      $('legacyCsrResult').textContent=result.gatewayId+' · SHA-256 '+result.csrSha256;
    }));
    $('agentRefresh').addEventListener('click',()=>run(refresh));
    $('maintenanceReview').addEventListener('click', () => action(async () => {
      maintenance = null;
      maintenanceNotice = 'reading';
      renderMaintenance();
      try {
        await refresh();
        maintenanceNotice = 'reading';
        const value = await invoke('agent-maintenance-state', []);
        if (value.review.schemaVersion !== 1 || value.review.initializationId !== current.initializationId) {
          throw new Error('changed');
        }
        if (value.active !== null) readMaintenanceOperation(value.active);
        maintenance = value.review;
        maintenanceDigest = value.canStop === true && /^[a-f0-9]{64}$/.test(value.reviewSha256) ? value.reviewSha256 : null;
        maintenanceNotice = maintenance.executions === null ? 'partial' :
          maintenanceDigest || value.active ? 'reviewed' : 'blocked';
      } catch {
        maintenanceNotice = 'unknown';
      } finally {
        render();
      }
    }));
    $('gatewayStopForm').addEventListener('submit', event => {
      event.preventDefault();
      if (getBusy() || !maintenanceDigest || !$('gatewayStopForm').reportValidity()) return;
      const submitted = {operationId:crypto.randomUUID(), initializationId:current.initializationId};
      const review = maintenanceDigest;
      void action(async () => {
        maintenanceDigest = null;
        $('gatewayStopConfirm').checked = false;
        maintenanceOperation = {...submitted, state:'UNKNOWN', currentStopped:false, authorizationId:null};
        operationNotice = 'verifying';
        render();
        try {
          const result = await invoke('agent-maintenance-stop', [...operationArgs(submitted), '--review', review]);
          await refresh();
          readMaintenanceOperation(result, submitted.operationId);
        } catch {
          operationNotice = 'UNKNOWN';
        } finally {
          render();
        }
      });
    });
    $('gatewayMaintenanceObserve').addEventListener('click', () => action(async () => {
      try {
        await refresh();
        if (maintenanceOperation !== null) {
          const original = maintenanceOperation.operationId;
          readMaintenanceOperation(await invoke('agent-maintenance-status', operationArgs(maintenanceOperation)), original);
        } else operationNotice = 'noOperation';
      } catch {
        operationNotice = 'UNKNOWN';
      } finally {
        render();
      }
    }));
    function canVerifyMaintenance(capability) {
      return maintenanceOperation?.state === 'UNKNOWN' && maintenanceOperation[capability] === true;
    }
    async function verifyMaintenance(event, capability, command) {
      if (getBusy() || !canVerifyMaintenance(capability)) return;
      const submitted = maintenanceOperation;
      const button = event.currentTarget;
      const focused = document.activeElement === button;
      await action(async () => {
        try {
          const result = await invoke(command, operationArgs(submitted));
          await refresh();
          readMaintenanceOperation(result, submitted.operationId);
        } catch {
          operationNotice = 'UNKNOWN';
        } finally {
          render();
        }
      });
      if (focused) (button.hidden ? $('gatewayMaintenanceObserve') : button).focus();
    }
    $('gatewayMaintenanceVerifyStop').addEventListener('click', event =>
      verifyMaintenance(event, 'canVerifyStop', 'agent-maintenance-verify-stop'));
    $('gatewayMaintenanceVerifyActivation').addEventListener('click', event =>
      verifyMaintenance(event, 'canVerifyActivation', 'agent-maintenance-verify-activation'));
    $('gatewayMaintenanceActivate').addEventListener('click', () => action(async () => {
      if (!stoppedForMaintenance()) return;
      const submitted = maintenanceOperation;
      operationNotice = 'verifying';
      render();
      try {
        const result = await invoke('agent-maintenance-activate', operationArgs(submitted));
        await refresh();
        readMaintenanceOperation(result, submitted.operationId);
      } catch {
        maintenanceOperation = {...submitted, state:'UNKNOWN', currentStopped:false};
        operationNotice = 'UNKNOWN';
      } finally {
        render();
      }
    }));
    $('agentGrantForm').addEventListener('submit',event=>{
      event.preventDefault();if(!$('agentGrantForm').reportValidity())return;
      if(getBusy() || $('agentGrant').disabled)return;
      const reviewed={initializationId:current.initializationId,sourceManifestSha256:current.sourceManifestSha256};
      run(()=>exclusive(async()=>{
        await refresh();
        if(current.initializationId!==reviewed.initializationId || current.sourceManifestSha256!==reviewed.sourceManifestSha256)throw new Error('changed');
        if(broken || saved || !local() || current.permission!=='NONE' || current.readiness!=='READY' || !stoppedForMaintenance())throw new Error('unavailable');
        persist({schemaVersion:1,initializationId:current.initializationId,requestId:crypto.randomUUID(),step:'REQUESTED'});
        accept(await invoke('agent-authorize',[...args(), '--maintenance', maintenanceOperation.operationId]));
        await refresh();
      }));
    });
    $('agentObserve').addEventListener('click',()=>run(async()=>{
      await refresh();if(broken || !matching())return;
      if(!saved){if(!current.requestId)return;persist({schemaVersion:1,initializationId:current.initializationId,requestId:current.requestId,step:'OBSERVED'});}
      accept(await invoke('agent-status',args()));
    }));
    $('agentComplete').addEventListener('click',()=>run(()=>exclusive(async()=>{
      await refresh();if(broken || !saved || !matching() || current.permission!=='PENDING'
          || current.requestId!==saved.requestId || !stoppedForMaintenance() || maintenanceOperation.authorizationId!==saved.requestId)return;
      persist({...saved,step:'COMPLETE_REQUESTED'});
      accept(await invoke('agent-complete',[...args(), '--maintenance', maintenanceOperation.operationId]));await refresh();
    })));
    render();return {render,buttons};
  };
})();
