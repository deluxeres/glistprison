#pragma once
#include "CoreMinimal.h"
#include "AnimGraphNode_SkeletalControlBase.h"
#include "AnimNode_GlistGroundFeet.h"
#include "AnimGraphNode_GlistGroundFeet.generated.h"

UCLASS()
class GLISTPRISONEDITOR_API UAnimGraphNode_GlistGroundFeet : public UAnimGraphNode_SkeletalControlBase
{
    GENERATED_BODY()
public:
    UPROPERTY(EditAnywhere,Category=Settings) FAnimNode_GlistGroundFeet Node;
    virtual FText GetNodeTitle(ENodeTitleType::Type) const override { return FText::FromString(TEXT("Glist Terrain Feet (current pose)")); }
protected:
    virtual const FAnimNode_SkeletalControlBase* GetNode() const override { return &Node; }
    virtual FText GetControllerDescription() const override { return FText::FromString(TEXT("Bounded terrain correction")); }
};
