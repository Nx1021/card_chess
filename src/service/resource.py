from typing import Optional
# 资源
class Resource:
    def __init__(self, mineral:int = 0, gas:int = 0) -> None:
        self.mineral:int = mineral  # 资源数量
        self.gas:int     = gas  # 资源数量

    def __copy__(self) -> "Resource":
        return Resource(self.mineral, self.gas)

    def reset(self):
        self.mineral = 0
        self.gas     = 0

    def add(self, resource:"Resource"):
        self.mineral += resource.mineral
        self.gas     += resource.gas

    def subtract(self, resource:"Resource"):
        if self.mineral >= resource.mineral:
            self.mineral -= resource.mineral
        else:
            raise ValueError("Not enough mineral")
        if self.gas >= resource.gas:
            self.gas -= resource.gas
        else:
            raise ValueError("Not enough gas")
        
    def multiply(self, factor:float):
        self.mineral = int(round(self.mineral * factor))
        self.gas     = int(round(self.gas * factor))

    def __repr__(self) -> str:
        return f"Resource(mineral={self.mineral}, gas={self.gas})"
    
    def can_afford(self, resource_cost:"Resource") -> bool:
        return self.mineral - resource_cost.mineral >= 0 and self.gas - resource_cost.gas >= 0

    def set_mineral(self, amount:Optional[int]) -> None:
        if isinstance(amount, int) and amount >= 0:
            self.mineral = amount

    def set_gas(self, amount:Optional[int]) -> None:
        if isinstance(amount, int) and amount >= 0:
            self.gas = amount

    def to_dict(self) -> dict:
        return {"mineral": self.mineral, "gas": self.gas}
    
    @classmethod
    def from_dict(cls, data:dict) -> "Resource":
        mineral = data.get("mineral", 0)
        gas     = data.get("gas", 0)
        return cls(mineral, gas)