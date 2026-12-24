#pragma once

#include "CoreMinimal.h"
#include "BoneControllers/AnimNode_SkeletalControlBase.h"
#include "AnimNode_GlistPullUp.generated.h"

/** Repositions the body relative to the crossbar, then solves each arm to its fixed grip. */
USTRUCT(BlueprintInternalUseOnly)
struct GLISTPRISON_API FAnimNode_GlistPullUp : public FAnimNode_SkeletalControlBase
{
    GENERATED_BODY()

    FAnimNode_GlistPullUp();
    virtual bool HasPreUpdate() const override { return true; }
    virtual void PreUpdate(const UAnimInstance* Instance) override;

protected:
    virtual void InitializeBoneReferences(const FBoneContainer& Bones) override;
    virtual bool IsValidToEvaluate(const USkeleton*, const FBoneContainer& Bones) override;
    virtual void EvaluateSkeletalControl_AnyThread(FComponentSpacePoseContext& Output, TArray<FBoneTransform>& Transforms) override;

private:
    static constexpr int32 DigitCount = 5;
    static constexpr int32 FingerJointCount = 4;

    void PoseFingers(FComponentSpacePoseContext& Context, int32 Side, const FTransform& OriginalWrist,
        const FTransform& GrippingWrist, TArray<FBoneTransform>& Transforms) const;
    void PoseBenchPress(FComponentSpacePoseContext& Context, TArray<FBoneTransform>& Transforms) const;
    void GripWrist(FComponentSpacePoseContext& Context, int32 Side, const FTransform& OriginalWrist,
        FTransform& Wrist, TArray<FBoneTransform>& Transforms) const;

    FBoneReference UpperArm[2];
    FBoneReference Forearm[2];
    FBoneReference Hand[2];
    FBoneReference Fingers[2][DigitCount][FingerJointCount];
    FBoneReference Head;
    FBoneReference Hips;
    FBoneReference Thigh[2], Shin[2], Foot[2], Toe[2];
    FVector Grip[2] = { FVector::ZeroVector, FVector::ZeroVector };
    FVector BarCenter = FVector::ZeroVector;
    FVector Up = FVector::UpVector;
    FVector Forward = FVector::ForwardVector;
    FVector Right = FVector::RightVector;
    float UnitsPerCentimeter = 1.f;
    float SmoothedProgress = 0.f;
    bool bHasGrip = false;
    bool bWasMounted = false;
    bool bBenchPress = false;
    FVector PadCenter = FVector::ZeroVector;
    FVector PressCenter = FVector::ZeroVector;
    FQuat BenchRotation = FQuat::Identity;
};
