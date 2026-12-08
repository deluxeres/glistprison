#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GlistCoopGameMode.generated.h"

UCLASS()
class GLISTPRISON_API AGlistCoopGameMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    virtual void PreLogin(const FString& Options,const FString& Address,const FUniqueNetIdRepl& UniqueId,FString& ErrorMessage) override;
};
