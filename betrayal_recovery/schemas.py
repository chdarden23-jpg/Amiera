from pydantic import BaseModel, Field, ConfigDict
class ProfileInput(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    ratings:dict[str,float]
    audio:bool=False
    motion:bool=False
    current_danger:bool=False
    medical_red_flag:bool=False
    overwhelm:bool=False
    consent:bool=False
    excluded_engines:list[str]=Field(default_factory=list,max_length=8)
class CognitiveResult(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True,allow_inf_nan=False)
    task: str
    level: int=Field(ge=1,le=6)
    accuracy: float|None=Field(default=None,ge=0,le=1)
    unique_count: int|None=Field(default=None,ge=0,le=10000)
    elapsed_seconds: float|None=Field(default=None,ge=0,le=7200)
class SessionInput(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    engine:str
    consent:bool
    before:float=Field(ge=0,le=10)
    after:float|None=Field(default=None,ge=0,le=10)
    adverse:bool=False
    condition:str|None=None
    audio_rendering:str|None=None
    elapsed_seconds:float=Field(ge=0,le=7200)
    cognitive_result:CognitiveResult|None=None
class DailyInput(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    date:str
    distress:float|None=Field(default=None,ge=0,le=10)
    interference:float|None=Field(default=None,ge=0,le=10)
    function:float|None=Field(default=None,ge=0,le=10)
    sleep_hours:float|None=Field(default=None,ge=0,le=24)
    checking_count:int|None=Field(default=None,ge=0,le=10000)
    trigger_count:int|None=Field(default=None,ge=0,le=10000)
    off_intervention:bool=False
    consent:bool


class AdaptiveInput(ProfileInput):
    completed:list[str]=Field(default_factory=list,max_length=8)
    willing:bool=True

class RenderInput(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    condition:str
    segment:int=Field(ge=1,le=8)
