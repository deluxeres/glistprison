#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "UnrealMonsterBrowserBridge.generated.h"

UCLASS()
class UNREALMONSTERBROWSER_API UUnrealMonsterBrowserBridge : public UObject
{
    GENERATED_BODY()

public:
    UFUNCTION()
    void Install(const FString& InstallUrl);
};
