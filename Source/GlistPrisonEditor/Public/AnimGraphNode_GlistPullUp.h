#pragma once

#include "AnimGraphNode_SkeletalControlBase.h"
#include "AnimNode_GlistPullUp.h"
#include "AnimGraphNode_GlistPullUp.generated.h"

UCLASS()
class UAnimGraphNode_GlistPullUp : public UAnimGraphNode_SkeletalControlBase
{
    GENERATED_BODY()

public:
    UPROPERTY(EditAnywhere, Category="Settings")
    FAnimNode_GlistPullUp Node;

    virtual FText GetNodeTitle(ENodeTitleType::Type) const override { return NSLOCTEXT("GlistAnim", "PullUp", "Glist Pull-Up Grip"); }

protected:
    virtual const FAnimNode_SkeletalControlBase* GetNode() const override { return &Node; }
    virtual FText GetControllerDescription() const override { return GetNodeTitle(ENodeTitleType::ListView); }
};
