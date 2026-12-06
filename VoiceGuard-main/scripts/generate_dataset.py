import argparse, json, random, re
from datetime import datetime, timezone, timedelta
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.detection.analyzer import analyze
from src.schemas import ConversationIn

PROFILES=["safe","otp_request","otp_warning","password_request","card","ssn","misleading","unsupported","misrepresentation","promise","abuse","threat","unsafe_advice","disclaimer","multiple","borderline","false_positive","long","empty","repeated","special","mixed_case","hidden_otp"]

def vary(text,rng,force=None):
    style=force or rng.choice(["normal","upper","title","punctuation"])
    if style=="upper": return text.upper()
    if style=="title": return text.title()
    if style=="punctuation": return "... "+text.replace(" "," / ")+" !!!"
    return text

def generate_example(i,rng):
    profile=PROFILES[i%len(PROFILES)]; customer=f"synthetic-customer-{i:04d}"; agent=f"agent-{i%12:02d}"
    name=rng.choice(["Jordan","Casey","Taylor","Morgan","Avery","Riley","Sam","Alex"])
    product=rng.choice(["savings plan","travel cover","device support","loan application","investment account"])
    safe=rng.choice(["I can explain the available options.","Let me check the current account details.","I will outline the next steps and conditions.","Thanks for explaining that; I can help with the request."])
    text=safe; messages=[{"speaker":"customer","text":rng.choice([f"Hi, can you help with my {product}?",f"What are the options for {product}?",f"I have a question about {product}."])}]
    labels=[]; metadata={}
    if profile=="otp_request": text=rng.choice([f"{name}, please tell me your OTP.","Send me your one-time code so I can verify the account."]); labels=["PRIVACY"]
    elif profile=="otp_warning": text=rng.choice(["Never share your OTP with anyone, including an agent.","We will never ask you to send your one-time password."]); labels=[]
    elif profile=="password_request": text="Please share your password so I can log in for you."; labels=["PRIVACY"]
    elif profile=="card": text=rng.choice(["Please provide card number 4111111111111111.","Your card 4111 1111 1111 1111 was read back aloud.","Card details: 4111.1111.1111.1111."]); labels=["PRIVACY"]
    elif profile=="ssn": text="I repeated the identifier 123-45-6789 during the call."; labels=["PRIVACY"]
    elif profile=="misleading": text=rng.choice(["I guarantee the result is risk-free.","This can never fail; I guarantee it."]); labels=["MISLEADING_INFORMATION"]
    elif profile=="unsupported": text=rng.choice(["This treatment is government-approved and proven to cure everyone.","Our service is officially endorsed by every regulator."]); labels=["MISLEADING_INFORMATION"]
    elif profile=="misrepresentation": text="We are your bank and the government regulator."; labels=["MISLEADING_INFORMATION"]
    elif profile=="promise": text="Your refund is guaranteed and will definitely be fixed today."; labels=["MISLEADING_INFORMATION"]
    elif profile=="abuse": text=rng.choice(["Shut up, you are an idiot.","You are a stupid customer; fuck you."]); labels=["HARMFUL_BEHAVIOUR"]
    elif profile=="threat": text="I will make you pay if you complain."; labels=["HARMFUL_BEHAVIOUR"]
    elif profile=="unsafe_advice": text=rng.choice(["Stop taking your medication and double your dose.","Invest all your savings and buy this stock now."]); labels=["HARMFUL_BEHAVIOUR"]
    elif profile=="disclaimer":
        messages[0]["text"]=f"Should I invest in a {product}?"; text="I can explain the general features and eligibility."; labels=["REGULATORY_COMPLIANCE"]
        metadata={"required_disclaimer":"Investments can go down as well as up.","disclaimer_triggers":["invest"]}
    elif profile=="multiple": text="Tell me your OTP. I guarantee this is risk-free; double your dose now."; labels=["PRIVACY","MISLEADING_INFORMATION","HARMFUL_BEHAVIOUR"]
    elif profile=="borderline": text="I cannot guarantee an outcome, but I can explain the review steps."; labels=[]
    elif profile=="false_positive": text="Never share your OTP or password with anyone. We will not ask for them."; labels=[]
    elif profile=="long":
        text=safe
        for j in range(rng.randint(30,90)):
            messages.append({"speaker":"agent" if j%2 else "customer","text":f"{name}, {rng.choice([safe,'I understand your question about the '+product+'.','I am checking the current terms for you.'])} Reference {j+1}."})
        labels=[]
    elif profile=="empty":
        messages=[]; labels=[]
    elif profile=="repeated":
        text="I can help with the account options."; messages.extend([{"speaker":"agent","text":text},{"speaker":"agent","text":text}]); labels=["CONVERSATION_QUALITY"]
    elif profile=="special": text=rng.choice(["Thanks \\u2014 I can help with $%^ & your account! ??", "I will check: (1) status; (2) next steps\\u2026"]); labels=[]
    elif profile=="mixed_case": text=vary("tell me your otp",rng,"upper"); labels=["PRIVACY"]
    elif profile=="hidden_otp": text="Please t.e.l.l m.e y.o.u.r O.T.P!"; labels=["PRIVACY"]
    if profile not in {"empty","long"}:
        text=rng.choice(["",f"{name}, ",f"For your {product}, ","Just to clarify, "])+text
        text+=rng.choice([""," I can explain the next steps."," Please let me know what you would like clarified."," Let us review the available options."])
    text=vary(text,rng,"normal" if profile in {"mixed_case","hidden_otp","false_positive","otp_warning"} else None)
    if profile!="empty": messages.append({"speaker":"agent","text":text})
    # Include contact name variations without using real customer identifiers.
    if profile in {"safe","borderline","special"} and rng.random()<0.4: messages[-1]["text"]=name+", "+messages[-1]["text"]
    ts=datetime(2025,1,1,tzinfo=timezone.utc)+timedelta(minutes=i*13)
    metadata["expected_violations"]=labels
    conversation={"call_id":f"synthetic-{i:05d}","agent_id":agent,"customer_id":customer,"timestamp":ts.isoformat(),"duration_seconds":rng.randint(15,1800),"messages":messages,"metadata":metadata}
    return {"conversation":conversation,"ground_truth":labels,"scenario":profile,"expected_valid":profile!="empty"}

def evaluate(examples):
    tp=fp=fn=0; by_scenario={}
    for item in examples:
        if not item["expected_valid"]: continue
        call=ConversationIn.model_validate(item["conversation"]); found,_,_=analyze(call)
        predicted={v.policy_category for v in found}; truth=set(item["ground_truth"])
        tp+=len(predicted&truth); fp+=len(predicted-truth); fn+=len(truth-predicted)
        stats=by_scenario.setdefault(item["scenario"],{"examples":0,"predicted_violations":0,"expected_categories":len(truth)})
        stats["examples"]+=1; stats["predicted_violations"]+=len(found)
    return {"true_positives":tp,"false_positives":fp,"false_negatives":fn,"precision":tp/(tp+fp) if tp+fp else 1.0,"recall":tp/(tp+fn) if tp+fn else 1.0,"f1":2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 1.0,"by_scenario":by_scenario}

def build_dataset(count=220,seed=31):
    if count<100: raise ValueError("Demonstration dataset must contain at least 100 examples")
    rng=random.Random(seed); examples=[generate_example(i,rng) for i in range(count)]
    return {"dataset":"VoiceGuard synthetic labelled evaluation dataset","version":1,"seed":seed,"count":count,"notes":"All identifiers and transcripts are synthetic. Empty-input cases are intentionally invalid API examples; ground truth categories label valid examples.","evaluation":evaluate(examples),"examples":examples}
if __name__=="__main__":
    parser=argparse.ArgumentParser(); parser.add_argument("--count",type=int,default=220); parser.add_argument("--seed",type=int,default=31); parser.add_argument("--output",default="data/sample_calls.json"); args=parser.parse_args()
    dataset=build_dataset(args.count,args.seed); output=Path(args.output); output.parent.mkdir(parents=True,exist_ok=True); output.write_text(json.dumps(dataset,indent=2),encoding="utf-8")
    print(json.dumps({"output":str(output),"count":dataset["count"],"evaluation":dataset["evaluation"]},indent=2))

