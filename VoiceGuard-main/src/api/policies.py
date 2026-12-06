from fastapi import APIRouter,HTTPException
from ..detection.analyzer import load_config,save_config
from ..schemas import PolicyConfig,PolicyRule
router=APIRouter(tags=["policies"])
@router.get("/policies")
def list_policies(): return load_config()
@router.post("/policies",status_code=201)
def create_policy(rule:PolicyRule):
    config=load_config()
    if any(old["rule_id"]==rule.rule_id for old in config["rules"]): raise HTTPException(409,"Policy rule_id already exists")
    config["rules"].append(rule.model_dump()); save_config(config)
    return {"created":True,"rule":rule.model_dump()}
@router.put("/policies")
def replace_all(config:PolicyConfig):
    data=config.model_dump(); weights=data["scoring"].get("weights",{})
    if set(weights)!={"LOW","MEDIUM","HIGH","CRITICAL"} or any(not isinstance(value,int) or value<1 for value in weights.values()):
        raise HTTPException(422,"Provide positive integer weights for all four severity levels")
    if not isinstance(data["scoring"].get("points_per_weight"),int) or data["scoring"]["points_per_weight"]<1:
        raise HTTPException(422,"points_per_weight must be a positive integer")
    save_config(data)
    return {"updated":True,"rule_count":len(data["rules"]),"message":"Changes apply to subsequent audits."}
@router.put("/policies/{policy_id}")
def update_policy(policy_id:str,rule:PolicyRule):
    if policy_id!=rule.rule_id: raise HTTPException(422,"Path policy_id must match body rule_id")
    config=load_config()
    for index,old in enumerate(config["rules"]):
        if old["rule_id"]==policy_id:
            config["rules"][index]=rule.model_dump(); save_config(config)
            return {"updated":True,"rule":rule.model_dump()}
    raise HTTPException(404,"Policy not found")
