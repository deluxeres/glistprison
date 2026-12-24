#include "AnimNode_GlistPullUp.h"

#include "Animation/AnimInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GlistCharacter.h"
#include "GlistBenchPress.h"
#include "GlistPullUpBar.h"
#include "TwoBoneIK.h"

FAnimNode_GlistPullUp::FAnimNode_GlistPullUp()
{
    UpperArm[0].BoneName = TEXT("mixamorig_LeftArm");
    UpperArm[1].BoneName = TEXT("mixamorig_RightArm");
    Forearm[0].BoneName = TEXT("mixamorig_LeftForeArm");
    Forearm[1].BoneName = TEXT("mixamorig_RightForeArm");
    Hand[0].BoneName = TEXT("mixamorig_LeftHand");
    Hand[1].BoneName = TEXT("mixamorig_RightHand");
    Head.BoneName = TEXT("mixamorig_Head");
    Hips.BoneName = TEXT("mixamorig_Hips");
    const TCHAR* Digits[DigitCount] = {TEXT("Middle"), TEXT("Index"), TEXT("Ring"), TEXT("Pinky"), TEXT("Thumb")};
    for (int32 Side = 0; Side < 2; ++Side)
    {
        const FString Prefix = Side == 0 ? TEXT("mixamorig_Left") : TEXT("mixamorig_Right");
        Thigh[Side].BoneName = FName(*(Prefix + TEXT("UpLeg")));
        Shin[Side].BoneName = FName(*(Prefix + TEXT("Leg")));
        Foot[Side].BoneName = FName(*(Prefix + TEXT("Foot")));
        Toe[Side].BoneName = FName(*(Prefix + TEXT("ToeBase")));
        for (int32 Digit = 0; Digit < DigitCount; ++Digit)
            for (int32 Joint = 0; Joint < FingerJointCount; ++Joint)
                Fingers[Side][Digit][Joint].BoneName = FName(*FString::Printf(TEXT("mixamorig_%sHand%s%d"),
                    Side == 0 ? TEXT("Left") : TEXT("Right"), Digits[Digit], Joint + 1));
    }
}

void FAnimNode_GlistPullUp::InitializeBoneReferences(const FBoneContainer& Bones)
{
    Head.Initialize(Bones);
    Hips.Initialize(Bones);
    for (int32 Side = 0; Side < 2; ++Side)
    {
        UpperArm[Side].Initialize(Bones);
        Forearm[Side].Initialize(Bones);
        Hand[Side].Initialize(Bones);
        Thigh[Side].Initialize(Bones);
        Shin[Side].Initialize(Bones);
        Foot[Side].Initialize(Bones);
        Toe[Side].Initialize(Bones);
        for (auto& Digit : Fingers[Side])
            for (FBoneReference& Joint : Digit)
                Joint.Initialize(Bones);
    }
}

bool FAnimNode_GlistPullUp::IsValidToEvaluate(const USkeleton*, const FBoneContainer& Bones)
{
    return bHasGrip && Head.IsValidToEvaluate(Bones)
        && UpperArm[0].IsValidToEvaluate(Bones) && UpperArm[1].IsValidToEvaluate(Bones)
        && Forearm[0].IsValidToEvaluate(Bones) && Forearm[1].IsValidToEvaluate(Bones)
        && Hand[0].IsValidToEvaluate(Bones) && Hand[1].IsValidToEvaluate(Bones);
}

void FAnimNode_GlistPullUp::PreUpdate(const UAnimInstance* Instance)
{
    const auto* Player = Cast<AGlistCharacter>(Instance->TryGetPawnOwner());
    const auto* Mesh = Instance->GetSkelMeshComponent();
    const auto* Bar = Player ? Player->GetPullUpBar() : nullptr;
    if (!Bar || !Mesh)
    {
        bWasMounted = false;
        return;
    }

    const FTransform& Frame = Mesh->GetComponentTransform();
    Grip[0] = Frame.InverseTransformPosition(Bar->GetGripPoint(*Player, false));
    Grip[1] = Frame.InverseTransformPosition(Bar->GetGripPoint(*Player, true));
    BarCenter = Frame.InverseTransformPosition(Bar->GetActorLocation());
    Up = Frame.InverseTransformVectorNoScale(FVector::UpVector);
    Forward = Frame.InverseTransformVectorNoScale(Player->GetActorForwardVector());
    Right = Frame.InverseTransformVectorNoScale(Player->GetActorRightVector());
    UnitsPerCentimeter = Frame.InverseTransformVector(FVector::UpVector).Size();
    const auto* Bench = Cast<AGlistBenchPress>(Bar);
    bBenchPress = Bench != nullptr;
    if (Bench)
    {
        const FVector BenchForward = Frame.InverseTransformVectorNoScale(Bench->GetActorForwardVector());
        BenchRotation = FRotationMatrix::MakeFromXZ(Up, -BenchForward).ToQuat()
            * FRotationMatrix::MakeFromXZ(Forward, Up).ToQuat().Inverse();
        PadCenter = Frame.InverseTransformPosition(Bench->GetPadLocation());
        BarCenter = Frame.InverseTransformPosition(Bench->GetBarCenter());
        PressCenter = Frame.InverseTransformPosition(Bench->GetPressBottom());
        Forward = BenchForward;
        Right = Frame.InverseTransformVectorNoScale(Bench->GetActorRightVector());
        Up *= -1.;
    }
    SmoothedProgress = bWasMounted
        ? FMath::FInterpConstantTo(SmoothedProgress, Bar->GetProgress(), Player->GetWorld()->GetDeltaSeconds(), 2.8f)
        : Bar->GetProgress();
    bWasMounted = true;
    bHasGrip = true;
}

void FAnimNode_GlistPullUp::EvaluateSkeletalControl_AnyThread(FComponentSpacePoseContext& Output, TArray<FBoneTransform>& Transforms)
{
    if (bBenchPress)
    {
        PoseBenchPress(Output, Transforms);
        return;
    }
    const auto& Bones = Output.Pose.GetPose().GetBoneContainer();
    FTransform Shoulder[2], Elbow[2], Wrist[2];
    for (int32 Side = 0; Side < 2; ++Side)
    {
        Shoulder[Side] = Output.Pose.GetComponentSpaceTransform(UpperArm[Side].GetCompactPoseIndex(Bones));
        Elbow[Side] = Output.Pose.GetComponentSpaceTransform(Forearm[Side].GetCompactPoseIndex(Bones));
        Wrist[Side] = Output.Pose.GetComponentSpaceTransform(Hand[Side].GetCompactPoseIndex(Bones));
    }
    const FVector ShoulderMidpoint = (Shoulder[0].GetLocation() + Shoulder[1].GetLocation()) * .5;
    const FVector GripMidpoint = (Grip[0] + Grip[1]) * .5;
    const float Lift = FMath::SmoothStep(0.f, 1.f, SmoothedProgress);
    const FVector Across = FVector::VectorPlaneProject(GripMidpoint - ShoulderMidpoint, Up)
        - Forward * FMath::Lerp(22.f, 13.f, Lift) * UnitsPerCentimeter;

    // Measure both arms in the incoming pose so shorter rigs can still reach both grips.
    double HangingDistance = TNumericLimits<double>::Max();
    for (int32 Side = 0; Side < 2; ++Side)
    {
        const double ArmLength = FVector::Distance(Shoulder[Side].GetLocation(), Elbow[Side].GetLocation())
            + FVector::Distance(Elbow[Side].GetLocation(), Wrist[Side].GetLocation());
        const FVector HorizontalReach = FVector::VectorPlaneProject(Grip[Side] - Shoulder[Side].GetLocation() - Across, Up);
        HangingDistance = FMath::Min(HangingDistance,
            FMath::Sqrt(FMath::Max(0., FMath::Square(ArmLength * .96) - HorizontalReach.SizeSquared())));
    }

    const FVector HeadPosition = Output.Pose.GetComponentSpaceTransform(Head.GetCompactPoseIndex(Bones)).GetLocation();
    const double RestOffset = FVector::DotProduct(GripMidpoint - ShoulderMidpoint, Up) - HangingDistance;
    const double RaisedOffset = FVector::DotProduct(GripMidpoint - HeadPosition, Up) + 10.f * UnitsPerCentimeter;
    const FVector Offset = Across + Up * FMath::Lerp(RestOffset, FMath::Max(RestOffset, RaisedOffset), Lift);

    const FCompactPoseBoneIndex Root(0);
    FTransform RootTransform = Output.Pose.GetComponentSpaceTransform(Root);
    RootTransform.AddToTranslation(Offset);
    Transforms.Emplace(Root, RootTransform);
    for (int32 Side = 0; Side < 2; ++Side)
    {
        const FTransform OriginalWrist = Wrist[Side];
        Shoulder[Side].AddToTranslation(Offset);
        Elbow[Side].AddToTranslation(Offset);
        Wrist[Side].AddToTranslation(Offset);
        const FVector Pole = Shoulder[Side].GetLocation()
            + (Right * (Side == 0 ? -.66 : .66) - Up * .7 - Forward * .25) * 70.f * UnitsPerCentimeter;
        AnimationCore::SolveTwoBoneIK(Shoulder[Side], Elbow[Side], Wrist[Side], Pole, Grip[Side], false, 1.f, 1.f);
        GripWrist(Output, Side, OriginalWrist, Wrist[Side], Transforms);
        Transforms.Emplace(UpperArm[Side].GetCompactPoseIndex(Bones), Shoulder[Side]);
        Transforms.Emplace(Forearm[Side].GetCompactPoseIndex(Bones), Elbow[Side]);
        Transforms.Emplace(Hand[Side].GetCompactPoseIndex(Bones), Wrist[Side]);
    }
    Transforms.Sort([](const FBoneTransform& A, const FBoneTransform& B) { return A.BoneIndex < B.BoneIndex; });
}

void FAnimNode_GlistPullUp::GripWrist(FComponentSpacePoseContext& Context, int32 Side,
    const FTransform& OriginalWrist, FTransform& Wrist, TArray<FBoneTransform>& Transforms) const
{
    const auto& Bones = Context.Pose.GetPose().GetBoneContainer();
    const auto& Middle = Fingers[Side][0][0];
    const auto& Thumb = Fingers[Side][4][0];
    if (!Middle.IsValidToEvaluate(Bones) || !Thumb.IsValidToEvaluate(Bones))
        return;
    const FVector Palm = Context.Pose.GetComponentSpaceTransform(Middle.GetCompactPoseIndex(Bones)).GetLocation() - OriginalWrist.GetLocation();
    const FVector ThumbSide = Context.Pose.GetComponentSpaceTransform(Thumb.GetCompactPoseIndex(Bones)).GetLocation() - OriginalWrist.GetLocation();
    if (FVector::CrossProduct(Palm, ThumbSide).IsNearlyZero())
        return;

    const FQuat IncomingPalm = FRotationMatrix::MakeFromXY(Palm, ThumbSide).ToQuat();
    const FQuat GrippingPalm = FRotationMatrix::MakeFromXY(Forward - Up * (bBenchPress ? .48 : .06),
        Right * (Side == 0 ? 1. : -1.)).ToQuat();
    Wrist.SetRotation((GrippingPalm * IncomingPalm.Inverse() * OriginalWrist.GetRotation()).GetNormalized());
    PoseFingers(Context, Side, OriginalWrist, Wrist, Transforms);
}

void FAnimNode_GlistPullUp::PoseBenchPress(FComponentSpacePoseContext& Context, TArray<FBoneTransform>& Transforms) const
{
    const auto& Bones = Context.Pose.GetPose().GetBoneContainer();
    if (!Hips.IsValidToEvaluate(Bones))
        return;
    const FCompactPoseBoneIndex Root(0);
    const FVector Hip = Context.Pose.GetComponentSpaceTransform(Hips.GetCompactPoseIndex(Bones)).GetLocation();
    const FVector WorldUp = -Up; // Finger curl is inverted because the bar sits above the wrist.
    const auto Get = [&](const FBoneReference& Bone)
    {
        return Context.Pose.GetComponentSpaceTransform(Bone.GetCompactPoseIndex(Bones));
    };
    const FVector Shoulders = (Get(UpperArm[0]).GetLocation() + Get(UpperArm[1]).GetLocation()) * .5;
    const double ShoulderAlong = FVector::DotProduct(BenchRotation.RotateVector(Shoulders - Hip), Forward);
    const double GripAlong = FVector::DotProduct(PressCenter - PadCenter, Forward);
    const double HipAlong = FMath::Clamp(GripAlong - ShoulderAlong - 12. * UnitsPerCentimeter,
        -6. * UnitsPerCentimeter, 53. * UnitsPerCentimeter);
    const FVector HipOnBench = PadCenter + WorldUp * 7. * UnitsPerCentimeter + Forward * HipAlong;
    const auto Recline = [&](FTransform Bone)
    {
        Bone.SetLocation(HipOnBench + BenchRotation.RotateVector(Bone.GetLocation() - Hip));
        Bone.SetRotation((BenchRotation * Bone.GetRotation()).GetNormalized());
        return Bone;
    };
    const auto Put = [&](const FBoneReference& Bone, const FTransform& Transform)
    {
        Transforms.Emplace(Bone.GetCompactPoseIndex(Bones), Transform);
    };
    Transforms.Emplace(Root, Recline(Context.Pose.GetComponentSpaceTransform(Root)));
    for (int32 Side = 0; Side < 2; ++Side)
    {
        const FVector Outward = Right * (Side == 0 ? -1. : 1.);
        FTransform Shoulder = Recline(Get(UpperArm[Side]));
        FTransform Elbow = Recline(Get(Forearm[Side]));
        const FTransform OriginalWrist = Get(Hand[Side]);
        FTransform Wrist = Recline(OriginalWrist);
        const FVector ElbowPole = Shoulder.GetLocation() + (Outward - WorldUp * .4 + Forward * .2) * 55.f * UnitsPerCentimeter;
        AnimationCore::SolveTwoBoneIK(Shoulder, Elbow, Wrist, ElbowPole, Grip[Side], false, 1.f, 1.f);
        GripWrist(Context, Side, OriginalWrist, Wrist, Transforms);
        Put(UpperArm[Side], Shoulder);
        Put(Forearm[Side], Elbow);
        Put(Hand[Side], Wrist);

        if (Thigh[Side].IsValidToEvaluate(Bones) && Shin[Side].IsValidToEvaluate(Bones) && Foot[Side].IsValidToEvaluate(Bones))
        {
            FTransform UpperLeg = Recline(Get(Thigh[Side]));
            FTransform LowerLeg = Recline(Get(Shin[Side]));
            FTransform Ankle = Recline(Get(Foot[Side]));
            const FVector Plant = HipOnBench + (Forward * 45. + Outward * 37. - WorldUp * 41.) * UnitsPerCentimeter;
            const FVector KneePole = UpperLeg.GetLocation() + (WorldUp + Forward * .45 + Outward * .36) * 55.f * UnitsPerCentimeter;
            AnimationCore::SolveTwoBoneIK(UpperLeg, LowerLeg, Ankle, KneePole, Plant, false, 1.f, 1.f);
            if (Toe[Side].IsValidToEvaluate(Bones))
            {
                const FVector ToeDirection = Recline(Get(Toe[Side])).GetLocation() - Recline(Get(Foot[Side])).GetLocation();
                if (!ToeDirection.IsNearlyZero())
                    Ankle.SetRotation((FQuat::FindBetweenNormals(ToeDirection.GetSafeNormal(), (Forward - WorldUp * .25).GetSafeNormal())
                        * Ankle.GetRotation()).GetNormalized());
            }
            Put(Thigh[Side], UpperLeg);
            Put(Shin[Side], LowerLeg);
            Put(Foot[Side], Ankle);
        }
    }
    Transforms.Sort([](const FBoneTransform& A, const FBoneTransform& B) { return A.BoneIndex < B.BoneIndex; });
}

void FAnimNode_GlistPullUp::PoseFingers(FComponentSpacePoseContext& Context, int32 Side,
    const FTransform& OriginalWrist, const FTransform& GrippingWrist, TArray<FBoneTransform>& Transforms) const
{
    const FBoneContainer& Bones = Context.Pose.GetPose().GetBoneContainer();
    const FVector TowardFingers = Right * (Side == 0 ? -1. : 1.);
    for (int32 Digit = 0; Digit < DigitCount; ++Digit)
    {
        const auto& Chain = Fingers[Side][Digit];
        if (!Chain[0].IsValidToEvaluate(Bones) || !Chain[1].IsValidToEvaluate(Bones) || !Chain[2].IsValidToEvaluate(Bones))
            continue;

        FTransform OriginalParent = OriginalWrist;
        FTransform GrippingParent = GrippingWrist;
        for (int32 Joint = 0; Joint < FingerJointCount - 1; ++Joint)
        {
            const auto Index = Chain[Joint].GetCompactPoseIndex(Bones);
            const FTransform Original = Context.Pose.GetComponentSpaceTransform(Index);
            const FTransform Local = Original.GetRelativeTransform(OriginalParent);
            FTransform Gripping = Local * GrippingParent;
            const FVector BoneAxis = Chain[Joint + 1].IsValidToEvaluate(Bones)
                ? Original.InverseTransformPosition(Context.Pose.GetComponentSpaceTransform(Chain[Joint + 1].GetCompactPoseIndex(Bones)).GetLocation())
                : Local.GetLocation();
            const FVector Direction = Gripping.TransformVectorNoScale(BoneAxis).GetSafeNormal();

            FVector Target;
            if (Digit == DigitCount - 1)
            {
                // The thumb closes across the near side against the curled fingers.
                const double Descent[3] = { .85, .58, .14 };
                const double Across[3] = { .18, .64, .75 };
                const double Reach = bBenchPress ? .28 + Joint * .18 : .65;
                Target = Forward * Reach - Up * Descent[Joint] + TowardFingers * Across[Joint];
            }
            else
            {
                // Place each joint one bone length farther around the bar, with room for finger thickness.
                const FVector Radial = FVector::VectorPlaneProject(Gripping.GetLocation() - BarCenter, Right);
                const FVector UnitRadial = Radial.GetSafeNormal(UE_SMALL_NUMBER, Up);
                const FVector Tangent = Forward * FVector::DotProduct(UnitRadial, Up) - Up * FVector::DotProduct(UnitRadial, Forward);
                const double Length = FMath::Max(BoneAxis.Size(), .1);
                const double Radius = FMath::Max(Radial.Size(), .1);
                const double NextRadius = FMath::Clamp((bBenchPress ? 4.5 : 5.8) * UnitsPerCentimeter,
                    FMath::Max(.1, Radius - .75 * Length), Radius + .75 * Length);
                const double Cosine = FMath::Clamp((FMath::Square(Radius) + FMath::Square(NextRadius) - FMath::Square(Length))
                    / (2. * Radius * NextRadius), -1., 1.);
                const double Sine = FMath::Sqrt(1. - FMath::Square(Cosine));
                Target = Tangent * (NextRadius * Sine) + UnitRadial * (NextRadius * Cosine - Radius);
            }
            if (!Direction.IsNearlyZero())
            {
                const FQuat Curl = FQuat::FindBetweenNormals(Direction, Target.GetSafeNormal());
                Gripping.SetRotation((Curl * Gripping.GetRotation()).GetNormalized());
            }
            Transforms.Emplace(Index, Gripping);
            OriginalParent = Original;
            GrippingParent = Gripping;
        }
    }
}
