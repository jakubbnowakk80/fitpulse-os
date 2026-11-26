from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationResponseDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_powiadomienia: int
    id_uzytkownika: int
    typ_zdarzenia: str
    tresc: str
    status: str
    data_utworzenia: datetime
