#include "AnimNode_GlistGroundFeet.h"
#include "GlistAnimInstance.h"
#include "GlistCharacter.h"
#include "Animation/AnimInstanceProxy.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Engine/World.h"
#include "TwoBoneIK.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

FAnimNode_GlistGroundFeet::FAnimNode_GlistGroundFeet()
{
    Feet[0].BoneName=TEXT("mixamorig_LeftFoot"); Feet[1].BoneName=TEXT("mixamorig_RightFoot");
    Knees[0].BoneName=TEXT("mixamorig_LeftLeg"); Knees[1].BoneName=TEXT("mixamorig_RightLeg");
    Thighs[0].BoneName=TEXT("mixamorig_LeftUpLeg"); Thighs[1].BoneName=TEXT("mixamorig_RightUpLeg");
    RightArm.BoneName = TEXT("mixamorig_RightArm");
    RightForearm.BoneName = TEXT("mixamorig_RightForeArm");
    RightHand.BoneName = TEXT("mixamorig_RightHand");
}
void FAnimNode_GlistGroundFeet::Initialize_AnyThread(const FAnimationInitializeContext& Context)
{
    FAnimNode_SkeletalControlBase::Initialize_AnyThread(Context);
    bHaveInputPose=false;
    ReachWeight = 0.f;
    for(int32 I=0;I<2;++I) { AppliedOffsets[I]=GroundOffsets[I]=0; AppliedTilts[I]=FQuat::Identity;bPlanted[I]=false;bUsedPlant[I]=false;PlantOffsets[I]=FVector::ZeroVector; }
}
void FAnimNode_GlistGroundFeet::InitializeBoneReferences(const FBoneContainer& Bones)
{
    for(int32 I=0;I<2;++I) { Feet[I].Initialize(Bones); Knees[I].Initialize(Bones); Thighs[I].Initialize(Bones); }
    RightArm.Initialize(Bones);
    RightForearm.Initialize(Bones);
    RightHand.Initialize(Bones);
}
bool FAnimNode_GlistGroundFeet::IsValidToEvaluate(const USkeleton*,const FBoneContainer& Bones)
{
    for(int32 I=0;I<2;++I) if(!Feet[I].IsValidToEvaluate(Bones)||!Knees[I].IsValidToEvaluate(Bones)||!Thighs[I].IsValidToEvaluate(Bones)) return false;
    return true;
}
void FAnimNode_GlistGroundFeet::PreUpdate(const UAnimInstance* Instance)
{
    const AGlistCharacter* Character=Cast<AGlistCharacter>(Instance->TryGetPawnOwner());
    const USkeletalMeshComponent* Mesh=Instance->GetSkelMeshComponent();
    auto* Anim=const_cast<UGlistAnimInstance*>(Cast<UGlistAnimInstance>(Instance));
    if(!Character||!Mesh||!Anim) { bGrounded=false; ReachWeight=0.f; return; }
    MeshToWorld=Mesh->GetComponentTransform();
    ReachWeight = Character->GetInteractionReach();
    if (ReachWeight > UE_KINDA_SMALL_NUMBER)
    {
        ReachTarget = MeshToWorld.InverseTransformPosition(Character->GetInteractionTarget());
        ReachElbowDirection = MeshToWorld.InverseTransformVectorNoScale(
            Character->GetActorRightVector() - FVector::UpVector * .7);
    }
    DeltaTime=FMath::Clamp(Character->GetWorld()->GetDeltaSeconds(),0.f,.05f);
    bGrounded=Anim->bEnableFootIK && Character->GetCharacterMovement()->IsMovingOnGround();
    GroundContactWeight = Anim->GroundContactWeight;
    bIdle=Anim->Speed<8.f && (Anim->bGround||Anim->bCrouched);
    bTurning=Anim->bTurnLeft||Anim->bTurnRight;
    const FVector Location=Character->GetActorLocation();
    if(FVector::DistSquared(Location,LastLocation)>FMath::Square(100.f))
    {
        bHaveInputPose=false;
        for(int32 I=0;I<2;++I) { AppliedOffsets[I]=0; AppliedTilts[I]=FQuat::Identity;bPlanted[I]=false;bUsedPlant[I]=false;PlantOffsets[I]=FVector::ZeroVector; }
    }
    LastLocation=Location;
    const auto& Floor=Character->GetCharacterMovement()->CurrentFloor;
    const float BaseZ=Floor.IsWalkableFloor() ? Floor.HitResult.ImpactPoint.Z : Location.Z-Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
    for(int32 I=0;I<2;++I)
    {
        GroundOffsets[I]=0; GroundNormals[I]=FVector::UpVector;
        if(bGrounded && bHaveInputPose)
        {
            // Only last frame's PRE-IK footprint is used for a game-thread terrain query.
            // The effector and knee are always taken from this frame's incoming pose below.
            const FVector Probe=MeshToWorld.TransformPosition(UnsolvedFeet[I]);
            FHitResult Hit;
            FCollisionQueryParams Params(SCENE_QUERY_STAT(GlistTerrainFeet),false,Character);
            if(Character->GetWorld()->LineTraceSingleByChannel(Hit,FVector(Probe.X,Probe.Y,BaseZ+35),FVector(Probe.X,Probe.Y,BaseZ-45),ECC_Visibility,Params) && Hit.ImpactNormal.Z>.75f)
            {
                const float Height=Hit.ImpactPoint.Z-BaseZ;
                // Dead zone: a flat floor must leave the authored gait untouched.
                GroundOffsets[I]=FMath::Abs(Height)>1.f ? FMath::Clamp(Height,-14.f,14.f) : 0.f;
                GroundNormals[I]=Hit.ImpactNormal;
            }
        }
    }
    // Diagnostics only; graph no longer consumes previous-frame solved foot targets.
    Anim->LeftIKAlpha=bGrounded ? GroundContactWeight : 0.f; Anim->RightIKAlpha=Anim->LeftIKAlpha;
    Anim->LeftFootRotation=AppliedTilts[0].Rotator(); Anim->RightFootRotation=AppliedTilts[1].Rotator();
    Anim->PelvisTranslation=FVector::ZeroVector;
    bDebugTest=FParse::Param(FCommandLine::Get(),TEXT("GlistMovementTest"));
}
void FAnimNode_GlistGroundFeet::EvaluateSkeletalControl_AnyThread(FComponentSpacePoseContext& Output,TArray<FBoneTransform>& Transforms)
{
    float MaxCorrection=0.f;
    const FBoneContainer& Bones=Output.Pose.GetPose().GetBoneContainer();
    const FName Curves[2]={TEXT("FootPlant_L"),TEXT("FootPlant_R")};
    for(int32 I=0;I<2;++I)
    {
        const auto FootIndex=Feet[I].GetCompactPoseIndex(Bones), KneeIndex=Knees[I].GetCompactPoseIndex(Bones), ThighIndex=Thighs[I].GetCompactPoseIndex(Bones);
        FTransform Foot=Output.Pose.GetComponentSpaceTransform(FootIndex);
        FTransform Knee=Output.Pose.GetComponentSpaceTransform(KneeIndex);
        FTransform Thigh=Output.Pose.GetComponentSpaceTransform(ThighIndex);
        UnsolvedFeet[I]=Foot.GetLocation();
        const float Contact=bGrounded && !bTurning ? GroundContactWeight * (bIdle ? 1.f : FMath::Clamp(Output.Curve.Get(Curves[I]),0.f,1.f)) : 0.f;
        AppliedOffsets[I]=FMath::FInterpTo(AppliedOffsets[I],GroundOffsets[I]*Contact,DeltaTime,12.f);
        const FVector UpCS=MeshToWorld.InverseTransformVectorNoScale(FVector::UpVector);
        // A short, bounded world-space plant stops contact feet drifting during acceleration.
        // Anchors come only from the unsolved animation; release on take-off, turning or a new swing.
        FVector PlantDelta=FVector::ZeroVector;
        const FVector WorldFoot=MeshToWorld.TransformPosition(Foot.GetLocation());
        if (!bGrounded || bTurning || Contact < .35f)
        {
            bPlanted[I] = false;
            bUsedPlant[I] = false;
        }
        else if (!bUsedPlant[I] && Contact > .7f)
        {
            PlantWorld[I] = WorldFoot;
            bPlanted[I] = true;
            bUsedPlant[I] = true;
        }
        if(bPlanted[I])
        {
            FVector Delta = PlantWorld[I] - WorldFoot;
            Delta.Z = 0.f;
            const float Distance = Delta.Size2D();
            // Let go gradually, then wait for the next swing before acquiring another anchor.
            const float AnchorWeight = 1.f - FMath::SmoothStep(6.f, 18.f, Distance);
            PlantDelta = MeshToWorld.InverseTransformVector(Delta.GetClampedToMaxSize(8.f)) * (Contact * AnchorWeight);
            if (Distance >= 18.f) bPlanted[I] = false;
        }
        PlantOffsets[I]=FMath::VInterpTo(PlantOffsets[I],PlantDelta,DeltaTime,24.f);
        const FVector Target=Foot.GetLocation()+UpCS*AppliedOffsets[I]+PlantOffsets[I];
        // Preserve the animated bend plane. Never invent a knee pole from a solved knee.
        const FVector Limb=(Foot.GetLocation()-Thigh.GetLocation()).GetSafeNormal();
        const FVector Bend=FVector::VectorPlaneProject(Knee.GetLocation()-Thigh.GetLocation(),Limb).GetSafeNormal();
        if((FMath::Abs(AppliedOffsets[I])>.01f||!PlantOffsets[I].IsNearlyZero(.01f)) && !Bend.IsNearlyZero())
        {
            AnimationCore::SolveTwoBoneIK(Thigh,Knee,Foot,Knee.GetLocation()+Bend*50.f,Target,false,1.f,1.f);
            Transforms.Emplace(ThighIndex,Thigh); Transforms.Emplace(KneeIndex,Knee);
        }
        const float Angle=FMath::Acos(FMath::Clamp(GroundNormals[I].Z,-1.f,1.f));
        const float TiltWeight=Angle>UE_SMALL_NUMBER ? FMath::Min(1.f,FMath::DegreesToRadians(20.f)/Angle)*Contact : 0.f;
        const FQuat WorldTilt=FQuat::Slerp(FQuat::Identity,FQuat::FindBetweenNormals(FVector::UpVector,GroundNormals[I]),TiltWeight);
        const FQuat TargetTilt=MeshToWorld.GetRotation().Inverse()*WorldTilt*MeshToWorld.GetRotation();
        AppliedTilts[I]=FQuat::Slerp(AppliedTilts[I],TargetTilt,FMath::Clamp(DeltaTime*12.f,0.f,1.f)).GetNormalized();
        Foot.SetRotation((AppliedTilts[I]*Foot.GetRotation()).GetNormalized());
        MaxCorrection=FMath::Max(MaxCorrection,float(FVector::Distance(Foot.GetLocation(),UnsolvedFeet[I])));
        if(!Foot.ContainsNaN()) Transforms.Emplace(FootIndex,Foot);
    }
    bHaveInputPose=true;
    DebugTime+=DeltaTime;
    if(bDebugTest && DebugTime>.5f)
    {
        DebugTime=0.f;
        UE_LOG(LogTemp,Display,TEXT("GLIST_FEET_POSE grounded=%d flat=%d correction=%.4f offsets=%.3f/%.3f"),bGrounded,FMath::Abs(GroundOffsets[0])+FMath::Abs(GroundOffsets[1])<.01f,MaxCorrection,AppliedOffsets[0],AppliedOffsets[1]);
    }
    ApplyInteractionReach(Output, Transforms);
    Transforms.Sort([](const FBoneTransform& A,const FBoneTransform& B){return A.BoneIndex<B.BoneIndex;});
}

void FAnimNode_GlistGroundFeet::ApplyInteractionReach(
    FComponentSpacePoseContext& Output, TArray<FBoneTransform>& Transforms) const
{
    const FBoneContainer& Bones = Output.Pose.GetPose().GetBoneContainer();
    if (ReachWeight <= UE_KINDA_SMALL_NUMBER || !RightArm.IsValidToEvaluate(Bones)
        || !RightForearm.IsValidToEvaluate(Bones) || !RightHand.IsValidToEvaluate(Bones))
        return;

    const auto ArmIndex = RightArm.GetCompactPoseIndex(Bones);
    const auto ElbowIndex = RightForearm.GetCompactPoseIndex(Bones);
    const auto HandIndex = RightHand.GetCompactPoseIndex(Bones);
    FTransform Arm = Output.Pose.GetComponentSpaceTransform(ArmIndex);
    FTransform Elbow = Output.Pose.GetComponentSpaceTransform(ElbowIndex);
    FTransform Hand = Output.Pose.GetComponentSpaceTransform(HandIndex);
    const FQuat WristFromElbow = Elbow.GetRotation().Inverse() * Hand.GetRotation();
    const FVector Shoulder = Arm.GetLocation();
    const double Length = FVector::Distance(Shoulder, Elbow.GetLocation())
        + FVector::Distance(Elbow.GetLocation(), Hand.GetLocation());
    // Reach toward the contact point without stretching the rig or pushing the wrist through the door.
    const FVector Direction = ReachTarget - Shoulder;
    if (Direction.IsNearlyZero() || Length < 1.f) return;
    const FVector Contact = Shoulder + Direction.GetSafeNormal()
        * FMath::Clamp(Direction.Size() - 6.0, Length * .18, Length * .94);
    const FVector Target = FMath::Lerp(Hand.GetLocation(), Contact, ReachWeight);
    const FVector Pole = Shoulder + ReachElbowDirection * Length;
    AnimationCore::SolveTwoBoneIK(Arm, Elbow, Hand, Pole, Target, false, 1.f, 1.f);
    Hand.SetRotation((Elbow.GetRotation() * WristFromElbow).GetNormalized());
    Transforms.Emplace(ArmIndex, Arm);
    Transforms.Emplace(ElbowIndex, Elbow);
    Transforms.Emplace(HandIndex, Hand);
}
