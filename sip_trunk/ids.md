Last login: Wed Dec  2 21:59:03 on ttys000
You have new mail.
chanakabandara@Chanakas-MacBook-Pro ~ % lk project list

╭──────────────────────────────────────────────────────────────────────────╮
│ LiveKit Cloud API (beta): your coding agent can now read your sessions'  │
│ transcripts, logs and traces. Sign in with lk cloud auth --user-auth to  │
│ try it. Docs: https://docs.livekit.io/intro/basics/cli/#improve          │
╰──────────────────────────────────────────────────────────────────────────╯

┌─────────────────────────────┬────────────┬──────────────────────────────────────┬──────────────────────────────┐
│ Name                        │ Project ID │ URL                                  │ API Key                      │
├─────────────────────────────┼────────────┼──────────────────────────────────────┼──────────────────────────────┤
│   dialog                    │            │ wss://dialog-ai-connect.cybergate.lk │ L4G6RQFZNWHGYWE              │
│ * aikit-uc2-hutch-cybergate │            │ wss://aikit.hutch.cybergate.lk       │ MH2xeweaz3yOUGGXFyNzc5IbkiXw │
└─────────────────────────────┴────────────┴──────────────────────────────────────┴──────────────────────────────┘
chanakabandara@Chanakas-MacBook-Pro ~ % lk sip inbound list

╭──────────────────────────────────────────────────────────────────────────╮
│ LiveKit Cloud API (beta): your coding agent can now read your sessions'  │
│ transcripts, logs and traces. Sign in with lk cloud auth --user-auth to  │
│ try it. Docs: https://docs.livekit.io/intro/basics/cli/#improve          │
╰──────────────────────────────────────────────────────────────────────────╯

Using project [aikit-uc2-hutch-cybergate]
┌─────────────────┬────────────────────────────────────────────────────────────┬────────────────────────────────────────┬───────────────────────────────────────────────────────────────────────────────────────────────────────────────────┬────────────────┬────────────────┬────────────┬─────────────────┬──────────┐
│ SipTrunkID      │ Name                                                       │ Numbers                                │ AllowedAddresses                                                                                                  │ AllowedNumbers │ Authentication │ Encryption │ Headers         │ Metadata │
├─────────────────┼────────────────────────────────────────────────────────────┼────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────┼────────────────┼────────────────┼────────────┼─────────────────┼──────────┤
│ ST_BZPHJAgaxMa4 │ Hutch MPBX Inbound Tunk - WebXPay En Si Ta AI Agent        │ hutch-webxpay-en-si-ta-ai-agent        │ 172.104.160.201/32,161.118.236.117/32,168.138.183.42/32,161.118.211.91/32,10.3.1.221/32,10.3.1.77/32,10.3.1.78/32 │                │                │ DISABLE    │ P-CID=sip.p_cid │          │
│ ST_RZodKqDJ2aEy │ Hutch MPBX Inbound Tunk - Kings Hospital En Si Ta AI Agent │ hutch-kings-hospital-en-si-ta-ai-agent │ 172.104.160.201/32,161.118.236.117/32,168.138.183.42/32,161.118.211.91/32,10.3.1.221/32,10.3.1.77/32,10.3.1.78/32 │                │                │ DISABLE    │ P-CID=sip.p_cid │          │
└─────────────────┴────────────────────────────────────────────────────────────┴────────────────────────────────────────┴───────────────────────────────────────────────────────────────────────────────────────────────────────────────────┴────────────────┴────────────────┴────────────┴─────────────────┴──────────┘
chanakabandara@Chanakas-MacBook-Pro ~ % lk sip dispatch list


╭──────────────────────────────────────────────────────────────────────────╮
│ LiveKit Cloud API (beta): your coding agent can now read your sessions'  │
│ transcripts, logs and traces. Sign in with lk cloud auth --user-auth to  │
│ try it. Docs: https://docs.livekit.io/intro/basics/cli/#improve          │
╰──────────────────────────────────────────────────────────────────────────╯

Using project [aikit-uc2-hutch-cybergate]
┌───────────────────┬────────────────────────────────────────┬─────────────────┬─────────────────────┬─────────────────────────┬─────┬────────────┬────────────────────────────────────────┐
│ SipDispatchRuleID │ Name                                   │ SipTrunks       │ Type                │ RoomName                │ Pin │ Attributes │ Agents                                 │
├───────────────────┼────────────────────────────────────────┼─────────────────┼─────────────────────┼─────────────────────────┼─────┼────────────┼────────────────────────────────────────┤
│ SDR_2M7ejoqYBPpk  │ hutch-webxpay-en-si-ta-ai-agent        │ ST_BZPHJAgaxMa4 │ Individual (Caller) │ call-_<caller>_<random> │     │ map[]      │ hutch-webxpay-en-si-ta-ai-agent        │
│ SDR_8HXcniJEdHUa  │                                        │ <any>           │ Individual (Caller) │ room_<caller>_<random>  │     │ map[]      │                                        │
│ SDR_o3CDJi7TdFCN  │ hutch-kings-hospital-en-si-ta-ai-agent │ ST_RZodKqDJ2aEy │ Individual (Caller) │ call-_<caller>_<random> │     │ map[]      │ hutch-kings-hospital-en-si-ta-ai-agent │
└───────────────────┴────────────────────────────────────────┴─────────────────┴─────────────────────┴─────────────────────────┴─────┴────────────┴────────────────────────────────────────┘
chanakabandara@Chanakas-MacBook-Pro ~ % 
chanakabandara@Chanakas-MacBook-Pro ~ % 
chanakabandara@Chanakas-MacBook-Pro ~ % 
chanakabandara@Chanakas-MacBook-Pro ~ % cd Desktop 
chanakabandara@Chanakas-MacBook-Pro Desktop % 
chanakabandara@Chanakas-MacBook-Pro Desktop % 
chanakabandara@Chanakas-MacBook-Pro Desktop % cd trunk 
chanakabandara@Chanakas-MacBook-Pro trunk % cd "self_hosted_lk_cloud_sip_trunking_latest/5. sip-trunking (aikit.uc2.hutch.cybergate.lk)/hutch_webxpay_final_english_ai_agent"
lk sip inbound create inbound-trunk.json

╭──────────────────────────────────────────────────────────────────────────╮
│ LiveKit Cloud API (beta): your coding agent can now read your sessions'  │
│ transcripts, logs and traces. Sign in with lk cloud auth --user-auth to  │
│ try it. Docs: https://docs.livekit.io/intro/basics/cli/#improve          │
╰──────────────────────────────────────────────────────────────────────────╯

Using project [aikit-uc2-hutch-cybergate]
SIPTrunkID: ST_MUUhpxyCsKxw
chanakabandara@Chanakas-MacBook-Pro hutch_webxpay_final_english_ai_agent % 
chanakabandara@Chanakas-MacBook-Pro hutch_webxpay_final_english_ai_agent % lk sip dispatch create dispatch-rule.json

╭──────────────────────────────────────────────────────────────────────────╮
│ LiveKit Cloud API (beta): your coding agent can now read your sessions'  │
│ transcripts, logs and traces. Sign in with lk cloud auth --user-auth to  │
│ try it. Docs: https://docs.livekit.io/intro/basics/cli/#improve          │
╰──────────────────────────────────────────────────────────────────────────╯

Using project [aikit-uc2-hutch-cybergate]
SIPDispatchRuleID: SDR_fbHtRzHncT6B
chanakabandara@Chanakas-MacBook-Pro hutch_webxpay_final_english_ai_agent % 
chanakabandara@Chanakas-MacBook-Pro hutch_webxpay_final_english_ai_agent % 
chanakabandara@Chanakas-MacBook-Pro hutch_webxpay_final_english_ai_agent % lk sip inbound list

╭──────────────────────────────────────────────────────────────────────────╮
│ LiveKit Cloud API (beta): your coding agent can now read your sessions'  │
│ transcripts, logs and traces. Sign in with lk cloud auth --user-auth to  │
│ try it. Docs: https://docs.livekit.io/intro/basics/cli/#improve          │
╰──────────────────────────────────────────────────────────────────────────╯

Using project [aikit-uc2-hutch-cybergate]
┌─────────────────┬────────────────────────────────────────────────────────────┬────────────────────────────────────────┬───────────────────────────────────────────────────────────────────────────────────────────────────────────────────┬────────────────┬────────────────┬────────────┬─────────────────┬──────────┐
│ SipTrunkID      │ Name                                                       │ Numbers                                │ AllowedAddresses                                                                                                  │ AllowedNumbers │ Authentication │ Encryption │ Headers         │ Metadata │
├─────────────────┼────────────────────────────────────────────────────────────┼────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────┼────────────────┼────────────────┼────────────┼─────────────────┼──────────┤
│ ST_BZPHJAgaxMa4 │ Hutch MPBX Inbound Tunk - WebXPay En Si Ta AI Agent        │ hutch-webxpay-en-si-ta-ai-agent        │ 172.104.160.201/32,161.118.236.117/32,168.138.183.42/32,161.118.211.91/32,10.3.1.221/32,10.3.1.77/32,10.3.1.78/32 │                │                │ DISABLE    │ P-CID=sip.p_cid │          │
│ ST_MUUhpxyCsKxw │ Hutch MPBX Inbound Trunk - WebXPay Final English AI Agent  │ hutch-webxpay-final-english-ai-agent   │ 172.104.160.201/32,161.118.236.117/32,168.138.183.42/32,161.118.211.91/32,10.3.1.221/32,10.3.1.77/32,10.3.1.78/32 │                │                │ DISABLE    │ P-CID=sip.p_cid │          │
│ ST_RZodKqDJ2aEy │ Hutch MPBX Inbound Tunk - Kings Hospital En Si Ta AI Agent │ hutch-kings-hospital-en-si-ta-ai-agent │ 172.104.160.201/32,161.118.236.117/32,168.138.183.42/32,161.118.211.91/32,10.3.1.221/32,10.3.1.77/32,10.3.1.78/32 │                │                │ DISABLE    │ P-CID=sip.p_cid │          │
└─────────────────┴────────────────────────────────────────────────────────────┴────────────────────────────────────────┴───────────────────────────────────────────────────────────────────────────────────────────────────────────────────┴────────────────┴────────────────┴────────────┴─────────────────┴──────────┘
chanakabandara@Chanakas-MacBook-Pro hutch_webxpay_final_english_ai_agent % 
chanakabandara@Chanakas-MacBook-Pro hutch_webxpay_final_english_ai_agent % 
chanakabandara@Chanakas-MacBook-Pro hutch_webxpay_final_english_ai_agent % lk sip dispatch list


╭──────────────────────────────────────────────────────────────────────────╮
│ LiveKit Cloud API (beta): your coding agent can now read your sessions'  │
│ transcripts, logs and traces. Sign in with lk cloud auth --user-auth to  │
│ try it. Docs: https://docs.livekit.io/intro/basics/cli/#improve          │
╰──────────────────────────────────────────────────────────────────────────╯

Using project [aikit-uc2-hutch-cybergate]
┌───────────────────┬────────────────────────────────────────┬─────────────────┬─────────────────────┬─────────────────────────┬─────┬────────────┬────────────────────────────────────────┐
│ SipDispatchRuleID │ Name                                   │ SipTrunks       │ Type                │ RoomName                │ Pin │ Attributes │ Agents                                 │
├───────────────────┼────────────────────────────────────────┼─────────────────┼─────────────────────┼─────────────────────────┼─────┼────────────┼────────────────────────────────────────┤
│ SDR_2M7ejoqYBPpk  │ hutch-webxpay-en-si-ta-ai-agent        │ ST_BZPHJAgaxMa4 │ Individual (Caller) │ call-_<caller>_<random> │     │ map[]      │ hutch-webxpay-en-si-ta-ai-agent        │
│ SDR_8HXcniJEdHUa  │                                        │ <any>           │ Individual (Caller) │ room_<caller>_<random>  │     │ map[]      │                                        │
│ SDR_fbHtRzHncT6B  │ hutch-webxpay-final-english-ai-agent   │ ST_MUUhpxyCsKxw │ Individual (Caller) │ call-_<caller>_<random> │     │ map[]      │ hutch-webxpay-final-english-ai-agent   │
│ SDR_o3CDJi7TdFCN  │ hutch-kings-hospital-en-si-ta-ai-agent │ ST_RZodKqDJ2aEy │ Individual (Caller) │ call-_<caller>_<random> │     │ map[]      │ hutch-kings-hospital-en-si-ta-ai-agent │
└───────────────────┴────────────────────────────────────────┴─────────────────┴─────────────────────┴─────────────────────────┴─────┴────────────┴────────────────────────────────────────┘
chanakabandara@Chanakas-MacBook-Pro hutch_webxpay_final_english_ai_agent % 
chanakabandara@Chanakas-MacBook-Pro hutch_webxpay_final_english_ai_agent % 
chanakabandara@Chanakas-MacBook-Pro hutch_webxpay_final_english_ai_agent % 
