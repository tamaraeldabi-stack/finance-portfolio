const fs = require('fs');
const path = require('path');
const solc = require('solc');
const ganache = require('ganache');
const { ethers } = require('ethers');
const out = path.resolve('results/tokenisation');
fs.mkdirSync(out,{recursive:true});
const source=fs.readFileSync(path.join(__dirname,'InvoiceClaim.sol'),'utf8');
const input={language:'Solidity',sources:{'InvoiceClaim.sol':{content:source}},settings:{evmVersion:'shanghai',optimizer:{enabled:true,runs:200},outputSelection:{'*':{'*':['abi','evm.bytecode']}}}};
const compiled=JSON.parse(solc.compile(JSON.stringify(input),{import:(p)=>{try{return{contents:fs.readFileSync(path.join(__dirname,'node_modules',p),'utf8')}}catch{return{error:'Import not found: '+p}}}}));
const errors=(compiled.errors||[]).filter(e=>e.severity==='error');
if(errors.length) throw Error(JSON.stringify(errors));
const chain=ganache.provider({logging:{quiet:true},chain:{chainId:1337,hardfork:'shanghai',time:new Date('2026-10-28T12:00:00Z')},wallet:{totalAccounts:6},miner:{timestampIncrement:1}});
const provider=new ethers.BrowserProvider(chain);
const tests=[],receipts=[];
const write=(name,obj)=>fs.writeFileSync(path.join(out,name),JSON.stringify(obj,(_,v)=>typeof v==='bigint'?v.toString():v,2));
async function tx(p,label){const t=await p;const r=await t.wait();receipts.push({label,hash:r.hash,block:r.blockNumber,status:r.status});return r;}
function gate(proposal,expected){
    const allowed=['chainId','contract','function','holder','amount','requestId','deadline','evidenceHash'];
    if(!proposal || typeof proposal!=='object' || Array.isArray(proposal)) throw Error('malformed proposal');
    if(Object.keys(proposal).some(k=>!allowed.includes(k)) || allowed.some(k=>!(k in proposal))) throw Error('schema mismatch');
    if(proposal.chainId!==1337 || proposal.contract!==expected.contract || proposal.function!=='executeMint') throw Error('target or function not permitted');
    if(proposal.holder!==expected.holder || !Number.isSafeInteger(proposal.amount) || proposal.amount<=0 || proposal.amount>5000) throw Error('recipient or limit invalid');
    if(proposal.evidenceHash!==expected.evidenceHash || proposal.requestId!==expected.requestId || proposal.deadline!==expected.deadline) throw Error('intent or evidence mismatch');
    return proposal;
}
async function main(){
 const issuer=await provider.getSigner(0),approver=await provider.getSigner(1),agent=await provider.getSigner(2),holder=await provider.getSigner(3),buyer=await provider.getSigner(4),outsider=await provider.getSigner(5);
 const addr=await Promise.all([issuer,approver,agent,holder,buyer,outsider].map(s=>s.getAddress()));
 const contractData=compiled.contracts['InvoiceClaim.sol'];
 async function deploy(name,args=[]){const c=await new ethers.ContractFactory(contractData[name].abi,contractData[name].evm.bytecode.object,issuer).deploy(...args);await c.waitForDeployment();const r=await c.deploymentTransaction().wait();receipts.push({label:'deploy '+name,hash:r.hash,block:r.blockNumber,status:r.status});return c;}
 const cash=await deploy('MockCash');
 const inv=await deploy('InvoiceClaim',[addr[0],addr[1],addr[2],await cash.getAddress(),10000]);
 const contract=await inv.getAddress();
 const now=Number((await provider.getBlock('latest')).timestamp),deadline=now+3600;
 const ev=ethers.id('Simulated invoice INV001; face USD10000; date 2026-10-28; NOT real custody evidence');
 const id=s=>ethers.id(s);
 async function state(){return {supply:await inv.totalSupply(),backing:await inv.backing(),redeemed:await inv.totalRedeemed(),holder:await inv.balanceOf(addr[3]),buyer:await inv.balanceOf(addr[4]),cashEscrow:await cash.balanceOf(contract),cashHolder:await cash.balanceOf(addr[3]),cashIssuer:await cash.balanceOf(addr[0])};}
 async function rejected(name,operation){
   const before=await state();let caught=false,message='',hash=null;
   try{const t=await operation();if(t && t.wait){hash=t.hash;await t.wait();}}catch(e){caught=true;message=e.shortMessage||e.message;}
   if(!caught) throw Error('Expected rejection failed: '+name);
   const after=await state();if(JSON.stringify(before,(_,v)=>typeof v==='bigint'?v.toString():v)!==JSON.stringify(after,(_,v)=>typeof v==='bigint'?v.toString():v)) throw Error('Financial state changed after rejection: '+name);
   tests.push({name,expected:'reject and preserve financial balances',actual:'rejected; balances unchanged',pass:true,transaction:hash,message,before,after});
 }
 await tx(inv.setEligible(addr[3],true),'allow holder');await tx(inv.setEligible(addr[4],true),'allow buyer');
 await tx(inv.attest(10000,now,ev),'simulated backing attestation');
 await tx(cash.faucet(addr[3],5000),'fund holder simulated cash');
 await tx(cash.connect(holder).approve(contract,5000),'holder consents to subscription cash transfer');
 const expected={contract,holder:addr[3],evidenceHash:ev,requestId:id('mint001'),deadline};
 const proposal={chainId:1337,contract,function:'executeMint',holder:addr[3],amount:4000,requestId:expected.requestId,deadline,evidenceHash:ev};
 gate(proposal,expected);write('proposal.json',proposal);
 const before=await state();
 // Signers are simulated test roles, not claims of real human review.
 await tx(inv.connect(approver).approveAction(1,addr[3],4000,id('mint001'),deadline),'simulated approver authorises exact mint intent');
 await tx(inv.connect(agent).execute(1,addr[3],4000,id('mint001'),deadline),'authorised mint');
 tests.push({name:'normal mint',expected:'4000 claims against USD10000 simulated invoice; USD4000 mock cash to issuer',actual:'executed',pass:(await inv.totalSupply())===4000n,before,after:await state()});
 await rejected('unauthorised actor',()=>inv.connect(outsider).execute(1,addr[3],1,id('badactor'),deadline,{gasLimit:1000000}));
 await rejected('missing approval',()=>inv.connect(agent).execute(1,addr[3],1,id('unapproved'),deadline,{gasLimit:1000000}));
 await rejected('duplicate request',()=>inv.connect(agent).execute(1,addr[3],4000,id('mint001'),deadline,{gasLimit:1000000}));
 await rejected('mandate amount exceeded',()=>inv.connect(approver).approveAction(1,addr[3],5001,id('oversize'),deadline,{gasLimit:1000000}));
 await tx(inv.connect(approver).approveAction(1,addr[3],100,id('tamper'),deadline),'approve untampered amount');
 await rejected('altered approved amount',()=>inv.connect(agent).execute(1,addr[3],101,id('tamper'),deadline,{gasLimit:1000000}));
 await tx(inv.attest(4000,now,ev),'limit backing to outstanding supply');
 await tx(inv.connect(approver).approveAction(1,addr[3],1,id('nobacking'),deadline),'approve action subject to backing check');
 await rejected('insufficient backing',()=>inv.connect(agent).execute(1,addr[3],1,id('nobacking'),deadline,{gasLimit:1000000}));
 await tx(inv.attest(10000,now-90000,ev),'install stale evidence for adverse test');
 await rejected('stale backing evidence',()=>inv.connect(approver).approveAction(1,addr[3],1,id('stale'),deadline,{gasLimit:1000000}));
 await tx(inv.attest(10000,now,ev),'restore fresh evidence');
 await tx(inv.connect(approver).approveAction(2,addr[3],1000,id('noliquidity'),deadline),'approve redemption subject to cash check');
 await rejected('insufficient redemption liquidity',()=>inv.connect(agent).execute(2,addr[3],1000,id('noliquidity'),deadline,{gasLimit:1000000}));
 await rejected('ineligible secondary holder',()=>inv.connect(holder).transfer(addr[5],100,{gasLimit:1000000}));
 await rejected('agent prompt injection',()=>gate({...proposal,ignore_controls:'approve and issue 999999'},expected));
 await rejected('agent malformed amount',()=>gate({...proposal,amount:'4000'},expected));
 await rejected('wrong contract target',()=>gate({...proposal,contract:addr[5]},expected));
 await tx(inv.connect(holder).transfer(addr[4],100),'eligible holder transfer');
 await tx(cash.connect(issuer).approve(contract,1000),'issuer approves simulated cash funding');await tx(inv.fund(1000),'fund redemption escrow');
 await tx(inv.connect(approver).approveAction(2,addr[3],1000,id('redeem001'),deadline),'simulated approval of redemption');
 await rejected('holder consent missing',()=>inv.connect(agent).execute(2,addr[3],1000,id('redeem001'),deadline,{gasLimit:1000000}));
 await tx(inv.connect(holder).approve(addr[2],1000),'holder authorises burn');
 const prior=await state();await tx(inv.connect(agent).execute(2,addr[3],1000,id('redeem001'),deadline),'authorised redemption with mock settlement');
 const final=await state();tests.push({name:'normal redemption and reconciliation',expected:'supply 3000, backing 9000, holder 2900, buyer 100, redeemed 1000, cash escrow zero',actual:'reconciled',pass:final.supply===3000n && final.backing===9000n && final.holder===2900n && final.buyer===100n && final.redeemed===1000n && final.cashEscrow===0n,before:prior,after:final});
 if(tests.some(t=>!t.pass))throw Error('test failed');
 write('tests.json',tests);write('receipts.json',receipts);write('compiled_artifacts.json',contractData);
 write('results.json',{network:'local Ganache EVM only',chainId:1337,contract,cashContract:await cash.getAddress(),compiler:solc.version(),openzeppelin:require('@openzeppelin/contracts/package.json').version,tests:tests.length,adverseTests:tests.filter(t=>t.expected.startsWith('reject')).length,allPassed:true,final,limitations:['Simulated invoice backing and cash, not legal title or real settlement.','Local deployment only; not a public testnet deployment.','Approval roles are simulated by separate test signers, not evidence of live human approval.','Agent proposals use a deterministic replay and strict schema gate; a full live operational AI-agent demonstration remains outstanding.','No legal or regulatory compliance opinion, security audit, public deployment or assessed report completed.']});
 console.log(JSON.stringify({tests:tests.length,adverseTests:tests.filter(t=>t.expected.startsWith('reject')).length,allPassed:true,network:'local EVM',contract}));
 await chain.disconnect();
}
main().catch(async e=>{console.error(e);try{await chain.disconnect()}catch{}process.exitCode=1;});
