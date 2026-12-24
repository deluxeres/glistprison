#pragma once
#include "CoreMinimal.h"
#include "BoneControllers/AnimNode_SkeletalControlBase.h"
#include "AnimNode_GlistGroundFeet.generated.h"

/** Final contact corrections for feet and interaction reach in the incoming pose. */
USTRUCT(BlueprintInternalUseOnly)
struct GLISTPRISON_API FAnimNode_GlistGroundFeet : public FAnimNode_SkeletalControlBase
{
    GENERATED_BODY()
    FAnimNode_GlistGroundFeet();
    virtual bool HasPreUpdate() const override { return true; }
    virtual void PreUpdate(const UAnimInstance* Instance) override;
    virtual void Initialize_AnyThread(const FAnimationInitializeContext& Context) override;
protected:
    virtual void InitializeBoneReferences(const FBoneContainer& Bones) override;
    virtual bool IsValidToEvaluate(const USkeleton*,const FBoneContainer& Bones) override;
    virtual void EvaluateSkeletalControl_AnyThread(FComponentSpacePoseContext& Output,TArray<FBoneTransform>& Transforms) override;
private:
    FBoneReference Feet[2], Knees[2], Thighs[2];
    FBoneReference RightArm, RightForearm, RightHand;
    void ApplyInteractionReach(FComponentSpacePoseContext& Output, TArray<FBoneTransform>& Transforms) const;
    FVector ReachTarget = FVector::ZeroVector;
    FVector ReachElbowDirection = FVector::ZeroVector;
    float ReachWeight = 0.f;
    FVector UnsolvedFeet[2] = {FVector::ZeroVector,FVector::ZeroVector};
    FVector GroundNormals[2] = {FVector::UpVector,FVector::UpVector};
    float GroundOffsets[2] = {0,0};
    float AppliedOffsets[2] = {0,0};
    FQuat AppliedTilts[2] = {FQuat::Identity,FQuat::Identity};
    FVector PlantWorld[2]={FVector::ZeroVector,FVector::ZeroVector};
    FVector PlantOffsets[2]={FVector::ZeroVector,FVector::ZeroVector};
    bool bPlanted[2]={false,false};
    bool bUsedPlant[2]={false,false};
    FTransform MeshToWorld = FTransform::Identity;
    FVector LastLocation = FVector::ZeroVector;
    float DeltaTime = 0.f;
    float GroundContactWeight = 1.f;
    float DebugTime = 0.f;
    bool bDebugTest = false;
    bool bHaveInputPose = false, bGrounded = false, bIdle = false, bTurning = false;
};
