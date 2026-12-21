#include "GlistLocomotionBuilder.h"
#include "GlistAnimInstance.h"
#include "GlistCharacter.h"
#include "GlistCoopGameMode.h"
#include "AnimGraphNode_GlistGroundFeet.h"
#include "AnimGraphNode_GlistPullUp.h"
#include "Animation/AnimBlueprint.h"
#include "Animation/AnimBlueprintGeneratedClass.h"
#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "Engine/SkeletalMesh.h"
#include "Components/SkeletalMeshComponent.h"
#include "Animation/BlendSpace.h"
#include "Animation/BlendSpace1D.h"
#include "Animation/AnimData/IAnimationDataController.h"
#include "Animation/AnimData/IAnimationDataModel.h"
#include "AnimationBlueprintLibrary.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "AnimGraphNode_Root.h"
#include "AnimGraphNode_StateMachine.h"
#include "AnimGraphNode_StateResult.h"
#include "AnimGraphNode_TransitionResult.h"
#include "AnimGraphNode_SequencePlayer.h"
#include "AnimGraphNode_SequenceEvaluator.h"
#include "AnimGraphNode_BlendSpacePlayer.h"
#include "AnimGraphNode_BlendListByBool.h"
#include "AnimGraphNode_ModifyBone.h"
#include "AnimGraphNode_TwoBoneIK.h"
#include "AnimGraphNode_LocalToComponentSpace.h"
#include "AnimGraphNode_ComponentToLocalSpace.h"
#include "AnimStateNode.h"
#include "AnimStateEntryNode.h"
#include "AnimStateTransitionNode.h"
#include "AnimationStateMachineGraph.h"
#include "EdGraph/EdGraph.h"
#include "EdGraph/EdGraphNodeUtils.h"
#include "EdGraphSchema_K2.h"
#include "K2Node_VariableGet.h"
#include "Kismet2/BlueprintEditorUtils.h"
#include "Kismet2/KismetEditorUtilities.h"
#include "KismetCompiler.h"
#include "GameFramework/GameModeBase.h"
#include "Misc/PackageName.h"
#include "UObject/SavePackage.h"
#include "HAL/FileManager.h"
#include "TwoBoneIK.h"

namespace
{
void Save(UObject* Object)
{
    UPackage* Package=Object->GetOutermost();
    Package->MarkAsFullyLoaded();
    Package->MarkPackageDirty();
    const FString File=FPackageName::LongPackageNameToFilename(Package->GetName(),FPackageName::GetAssetPackageExtension());
    IFileManager::Get().MakeDirectory(*FPaths::GetPath(File),true);
    FSavePackageArgs Args; Args.TopLevelFlags=RF_Public|RF_Standalone;
    check(UPackage::SavePackage(Package,Object,*File,Args));
}
template<class T> T* NewAsset(const FString& Path)
{
    UPackage* Package=CreatePackage(*Path);
    T* Object=NewObject<T>(Package,*FPackageName::GetLongPackageAssetName(Path),RF_Public|RF_Standalone);
    FAssetRegistryModule::AssetCreated(Object);
    return Object;
}
template<class T, class Configure> T* Node(UEdGraph* Graph, Configure Config)
{
    FGraphNodeCreator<T> Creator(*Graph);
    T* Result=Creator.CreateNode(); Config(Result); Creator.Finalize();
    Result->NodePosX=Graph->Nodes.Num()%6*300; Result->NodePosY=Graph->Nodes.Num()/6*210;
    return Result;
}
template<class T> T* Node(UEdGraph* Graph) { return Node<T>(Graph,[](T*){}); }
UEdGraphPin* Pin(UEdGraphNode* N,FName Name,EEdGraphPinDirection Direction)
{
    UEdGraphPin* P=N->FindPin(Name,Direction);
    if (!P && Direction==EGPD_Output)
    {
        TArray<UEdGraphPin*> Outputs; for (UEdGraphPin* Candidate:N->Pins) if (Candidate->Direction==EGPD_Output) Outputs.Add(Candidate);
        if (Outputs.Num()==1) P=Outputs[0];
    }
    checkf(P,TEXT("Missing pin %s on %s"),*Name.ToString(),*N->GetClass()->GetName());
    return P;
}
void Connect(UEdGraphNode* From,FName Output,UEdGraphNode* To,FName Input)
{
    check(From->GetGraph()->GetSchema()->TryCreateConnection(Pin(From,Output,EGPD_Output),Pin(To,Input,EGPD_Input)));
}
void Expose(UAnimGraphNode_Base* N,FName Property)
{
    for (int32 I=0;I<N->ShowPinForProperties.Num();++I)
        if (N->ShowPinForProperties[I].PropertyName==Property) { N->SetPinVisibility(true,I); break; }
    N->ReconstructNode();
}
void Variable(UEdGraph* Graph,FName Name,UEdGraphNode* Target,FName Input)
{
    auto* Get=Node<UK2Node_VariableGet>(Graph,[&](auto* N){ N->VariableReference.SetSelfMember(Name); });
    Connect(Get,Name,Target,Input);
}
FTransform BoneCS(UAnimSequence* Anim,FName Bone,int32 Frame)
{
    const auto& Ref=Anim->GetSkeleton()->GetReferenceSkeleton();
    int32 Index=Ref.FindBoneIndex(Bone);
    FTransform Transform=FTransform::Identity;
    const IAnimationDataModel* Model=Anim->GetDataModel();
    while (Index!=INDEX_NONE)
    {
        const FName Name=Ref.GetBoneName(Index);
        const FTransform Local=Model->IsValidBoneTrackName(Name) ? Model->GetBoneTrackTransform(Name,FFrameNumber(Frame)) : Ref.GetRefBonePose()[Index];
        Transform=Transform*Local;
        Index=Ref.GetParentIndex(Index);
    }
    return Transform;
}
void FootCurves(UAnimSequence* Anim,bool bMarkers)
{
    UAnimationBlueprintLibrary::RemoveAllAnimationSyncMarkers(Anim);
    if (bMarkers && !UAnimationBlueprintLibrary::IsValidAnimNotifyTrackName(Anim, TEXT("FootContacts")))
        UAnimationBlueprintLibrary::AddAnimationNotifyTrack(Anim,TEXT("FootContacts"),FLinearColor::Yellow);
    const int32 Count=Anim->GetDataModel()->GetNumberOfKeys();
    const FFrameRate Rate=Anim->GetDataModel()->GetFrameRate();
    for (int32 Side=0;Side<2;++Side)
    {
        const FName Bone=Side==0 ? TEXT("mixamorig_LeftFoot") : TEXT("mixamorig_RightFoot");
        const FName Curve=Side==0 ? TEXT("FootPlant_L") : TEXT("FootPlant_R");
        TArray<float> Heights,Times,Values;
        float Minimum=BIG_NUMBER;
        for (int32 F=0;F<Count;++F) { const float Height=BoneCS(Anim,Bone,F).GetLocation().Z; Heights.Add(Height); Minimum=FMath::Min(Minimum,Height); }
        for (int32 F=0;F<Count;++F)
        {
            Times.Add(Rate.AsSeconds(FFrameTime(F)));
            Values.Add(1.f-FMath::SmoothStep(Minimum+2.f,Minimum+9.f,Heights[F]));
        }
        UAnimationBlueprintLibrary::RemoveCurve(Anim,Curve);
        UAnimationBlueprintLibrary::AddCurve(Anim,Curve);
        UAnimationBlueprintLibrary::AddFloatCurveKeys(Anim,Curve,Times,Values);
        if (bMarkers)
        {
            for (int32 F=1;F<Count-1;++F)
                if (Values[F]>.65f && Values[F-1]<=.65f) UAnimationBlueprintLibrary::AddAnimationSyncMarker(Anim,Side==0 ? TEXT("PlantL") : TEXT("PlantR"),Times[F],TEXT("FootContacts"));
        }
    }
}
UAnimSequence* Clip(UAnimSequence* Source,const FString& Path,bool bTurn=false,bool bAir=false,float Start=0.f,float End=-1.f,bool bLand=false)
{
    UPackage* Package=CreatePackage(*Path);
    UAnimSequence* Result=CastChecked<UAnimSequence>(StaticDuplicateObject(Source,Package,*FPackageName::GetLongPackageAssetName(Path)));
    FAssetRegistryModule::AssetCreated(Result);
    IAnimationDataController& Controller=Result->GetController();
    Controller.OpenBracket(NSLOCTEXT("Glist","Normalize","Prepare in-place locomotion"));
    int32 Frames=Result->GetDataModel()->GetNumberOfFrames();
    const FFrameRate Rate=Result->GetDataModel()->GetFrameRate();
    int32 Last=End<0 ? Frames : FMath::Clamp(Rate.AsFrameTime(End).RoundToFrame().Value,2,Frames);
    int32 First=FMath::Clamp(Rate.AsFrameTime(Start).RoundToFrame().Value,0,Last-1);
    // ResizeInFrames can resize/resample tracks instead of extracting the desired source range.
    // Copy every joint's actual source keys explicitly; a landing must not contain take-off anticipation.
    Controller.SetNumberOfFrames(FFrameNumber(Last-First));
    const auto& Ref=Result->GetSkeleton()->GetReferenceSkeleton();
    for(int32 BoneIndex=0;BoneIndex<Ref.GetNum();++BoneIndex)
    {
        const FName Bone=Ref.GetBoneName(BoneIndex);
        if(!Source->GetDataModel()->IsValidBoneTrackName(Bone))continue;
        TArray<FTransform> Full;Source->GetDataModel()->GetBoneTrackTransforms(Bone,Full);
        TArray<FVector3f> P,S;TArray<FQuat4f> Q;
        for(int32 I=First;I<=Last;++I)
        {
            const auto& Key=Full[FMath::Min(I,Full.Num()-1)];P.Add(FVector3f(Key.GetLocation()));Q.Add(FQuat4f(Key.GetRotation()));S.Add(FVector3f(Key.GetScale3D()));
        }
        Controller.SetBoneTrackKeys(Bone,P,Q,S);
    }
    const FName Root=Ref.GetBoneName(0);
    const FTransform Reference=Ref.GetRefBonePose()[0];
    TArray<FTransform> Keys; Result->GetDataModel()->GetBoneTrackTransforms(Root,Keys);
    TArray<FVector3f> Positions,Scales; TArray<FQuat4f> Rotations;
    const float LandingBase=Keys.IsEmpty() ? Reference.GetLocation().Z : Keys.Last().GetLocation().Z;
    for (int32 KeyIndex=0;KeyIndex<Keys.Num();++KeyIndex)
    {
        const FTransform& Key=Keys[KeyIndex];
        FVector P=Key.GetLocation();
        // Remove travel, retain the small authored lateral weight shift instead of pinning the hips rigidly.
        const FVector Travel=FMath::Lerp(Keys[0].GetLocation(),Keys.Last().GetLocation(),float(KeyIndex)/FMath::Max(1,Keys.Num()-1));
        P.X=Reference.GetLocation().X+FMath::Clamp(P.X-Travel.X,-4.,4.);
        P.Y=Reference.GetLocation().Y+FMath::Clamp(P.Y-Travel.Y,-4.,4.);
        if (bAir) P.Z=Reference.GetLocation().Z;
        if (bLand) P.Z=Reference.GetLocation().Z+(Key.GetLocation().Z-LandingBase);
        FRotator Rotation=Key.GetRotation().Rotator();
        if (bTurn || bAir) Rotation.Yaw=Reference.Rotator().Yaw;
        Positions.Add(FVector3f(P)); Rotations.Add(FQuat4f(Rotation.Quaternion())); Scales.Add(FVector3f(Key.GetScale3D()));
    }
    Controller.SetBoneTrackKeys(Root,Positions,Rotations,Scales);
    Controller.CloseBracket();
    Result->bEnableRootMotion=false;
    Result->bForceRootLock=false; // Hips is the root: retain vertical bob and weight transfer.
    if (!bAir) FootCurves(Result,!bTurn && !bLand);
    Result->PostEditChange(); Save(Result);
    return Result;
}
UAnimStateNode* State(UAnimationStateMachineGraph* Graph,const FString& Name)
{
    auto* Result=Node<UAnimStateNode>(Graph);
    FBlueprintEditorUtils::RenameGraph(Result->BoundGraph,Name);
    return Result;
}
void Sequence(UAnimStateNode* State,UAnimSequence* Anim,bool bLoop)
{
    auto* Player=Node<UAnimGraphNode_SequencePlayer>(State->BoundGraph,[&](auto* N){ N->Node.SetSequence(Anim); N->Node.SetLoopAnimation(bLoop); });
    Connect(Player,TEXT("Pose"),State->GetResultNodeInsideState(),TEXT("Result"));
}
void EvaluateSequence(UAnimStateNode* State,UAnimSequence* Anim,FName Time)
{
    auto* Player=Node<UAnimGraphNode_SequenceEvaluator>(State->BoundGraph,[&](auto* N){N->Node.SetSequence(Anim);N->Node.SetShouldLoop(false);});
    Expose(Player,TEXT("ExplicitTime"));Variable(State->BoundGraph,Time,Player,TEXT("ExplicitTime"));
    Connect(Player,TEXT("Pose"),State->GetResultNodeInsideState(),TEXT("Result"));
}
float GaitSpeed(UAnimSequence* Anim)
{
    TArray<float> Speeds;
    const auto* Model=Anim->GetDataModel();const int32 Count=Model->GetNumberOfKeys();const double Dt=Model->GetFrameRate().AsInterval();
    for(FName Foot:{FName(TEXT("mixamorig_LeftFoot")),FName(TEXT("mixamorig_RightFoot"))})
    {
        TArray<FVector> P;float Low=BIG_NUMBER;
        for(int32 I=0;I<Count;++I){const FVector V=BoneCS(Anim,Foot,I).GetLocation();P.Add(V);Low=FMath::Min(Low,float(V.Z));}
        for(int32 I=1;I<Count;++I)if(P[I].Z<Low+5.f&&P[I-1].Z<Low+5.f)Speeds.Add(FVector::Dist2D(P[I],P[I-1])/Dt);
    }
    Speeds.Sort();return Speeds.Num()?FMath::Max(40.f,Speeds[Speeds.Num()/2]):220.f;
}
void Transition(UAnimStateNode* From,UAnimStateNode* To,FName Condition,float Duration=.15f)
{
    auto* T=Node<UAnimStateTransitionNode>(From->GetGraph());
    T->CreateConnections(From,To);
    T->CrossfadeDuration=Duration;
    T->BlendMode=EAlphaBlendOption::HermiteCubic;
    UAnimGraphNode_TransitionResult* Result=nullptr;
    for (UEdGraphNode* N:T->BoundGraph->Nodes) if (auto* R=Cast<UAnimGraphNode_TransitionResult>(N)) Result=R;
    check(Result);
    Variable(T->BoundGraph,Condition,Result,TEXT("bCanEnterTransition"));
}
UAnimGraphNode_ModifyBone* AddBoneControl(UEdGraph* Graph,UEdGraphNode* Previous,FName Bone,FName Value,bool bTranslation=false,FName Alpha=NAME_None)
{
    auto* M=Node<UAnimGraphNode_ModifyBone>(Graph,[&](auto* N)
    {
        N->Node.BoneToModify.BoneName=Bone;
        N->Node.RotationMode=bTranslation ? BMM_Ignore : BMM_Additive;
        N->Node.TranslationMode=bTranslation ? BMM_Additive : BMM_Ignore;
        N->Node.ScaleMode=BMM_Ignore;
        N->Node.RotationSpace=BCS_ComponentSpace;
        N->Node.TranslationSpace=BCS_ComponentSpace;
    });
    Expose(M,bTranslation ? TEXT("Translation") : TEXT("Rotation"));
    Variable(Graph,Value,M,bTranslation ? TEXT("Translation") : TEXT("Rotation"));
    if (!Alpha.IsNone()) { Expose(M,TEXT("Alpha")); Variable(Graph,Alpha,M,TEXT("Alpha")); }
    Connect(Previous,TEXT("ComponentPose"),M,TEXT("ComponentPose"));
    return M;
}
}

FString UGlistLocomotionBuilder::BuildDoraLocomotion(USkeletalMesh* Mesh,UAnimSequence* Idle,UAnimSequence* Walk,UAnimSequence* Run,const FString& Destination)
{
    if(!Mesh||!Idle||!Walk||!Run||Mesh->GetSkeleton()!=Idle->GetSkeleton()||Idle->GetSkeleton()!=Run->GetSkeleton()||Walk->GetSkeleton()!=Idle->GetSkeleton())return TEXT("ERROR: Dora skeletons must match");
    auto* Blend=NewAsset<UBlendSpace1D>(Destination/TEXT("BS_Dora_Locomotion"));
    Blend->SetSkeleton(Mesh->GetSkeleton());
    auto& Parameter=const_cast<FBlendParameter&>(Blend->GetBlendParameter(0));
    Parameter.DisplayName=TEXT("Speed cm/s");Parameter.Min=0;Parameter.Max=450;Parameter.GridNum=9;
    Blend->InterpolationParam[0].InterpolationTime=.12f;
    Blend->TargetWeightInterpolationSpeedPerSec=8.f;
    Blend->AddSample(Idle,FVector::ZeroVector);
    Blend->AddSample(Walk,FVector(220,0,0));
    const int32 RunIndex=Blend->AddSample(Run,FVector(450,0,0));
    const_cast<FBlendSample&>(Blend->GetBlendSample(RunIndex)).RateScale=1.2f;
    Blend->ValidateSampleData();Blend->ResampleData();Blend->PostEditChange();Save(Blend);
    return TEXT("SUCCESS: Dora Idle_9, Walking and Run_02 at 1.2x playback; movement speeds unchanged");
}
FString UGlistLocomotionBuilder::BuildInmateLocomotion(USkeletalMesh* Mesh,const TMap<FName,UAnimSequence*>& Clips,const FString& Destination,bool bCreatePawnAssets)
{
    if (!Mesh || !Mesh->GetSkeleton()) return TEXT("ERROR: missing skeletal mesh");
    const TCHAR* Required[]={TEXT("Idle_11"),TEXT("Walking"),TEXT("Running"),TEXT("Walk_Backward"),TEXT("Idle_Turn_Left"),TEXT("Idle_Turn_Right"),TEXT("Regular_Jump"),TEXT("Back_Jump")};
    for (const TCHAR* Name:Required) if (!Clips.Contains(FName(Name)) || !Clips[FName(Name)]) return TEXT("ERROR: missing ")+FString(Name);
    auto Prepare=[&](FName Name) { return Clip(Clips[Name],Destination/TEXT("Animations")/(TEXT("A_")+Name.ToString()),Name.ToString().Contains(TEXT("Turn"))); };
    UAnimSequence* Idle=Prepare(TEXT("Idle_11"));
    UAnimSequence* Walk=Prepare(TEXT("Walking"));
    UAnimSequence* Run=Prepare(TEXT("Running"));
    UAnimSequence* Back=Prepare(TEXT("Walk_Backward"));
    UAnimSequence* Left=Prepare(TEXT("Idle_Turn_Left"));
    UAnimSequence* Right=Prepare(TEXT("Idle_Turn_Right"));
    // Split the provided jump at its actual root apex, not an invented airborne pose.
    auto ApexTime=[](UAnimSequence* Anim)
    {
        const FName Root=Anim->GetSkeleton()->GetReferenceSkeleton().GetBoneName(0);
        TArray<FTransform> Keys; Anim->GetDataModel()->GetBoneTrackTransforms(Root,Keys);
        int32 Apex=0; for (int32 I=1;I<Keys.Num();++I) if (Keys[I].GetLocation().Z>Keys[Apex].GetLocation().Z) Apex=I;
        return Anim->GetDataModel()->GetFrameRate().AsSeconds(FFrameTime(Apex));
    };
    UAnimSequence* JumpSource=Clips[TEXT("Regular_Jump")];
    UAnimSequence* BackSource=Clips[TEXT("Back_Jump")];
    const float Apex=FMath::Clamp(float(ApexTime(JumpSource)),.15f,float(JumpSource->GetPlayLength())-.15f);
    const float BackApex=FMath::Clamp(float(ApexTime(BackSource)),.1f,float(BackSource->GetPlayLength())-.1f);
    auto Contacts=[](UAnimSequence* Anim,float AtApex)
    {
        const auto* Model=Anim->GetDataModel();const int32 Count=Model->GetNumberOfKeys();const auto Rate=Model->GetFrameRate();TArray<float> Heights;float Low=BIG_NUMBER;
        for(int32 I=0;I<Count;++I){float H=FMath::Min(BoneCS(Anim,TEXT("mixamorig_LeftFoot"),I).GetLocation().Z,BoneCS(Anim,TEXT("mixamorig_RightFoot"),I).GetLocation().Z);Heights.Add(H);Low=FMath::Min(Low,H);}
        int32 Take=0,Land=Count-1;const int32 ApexFrame=Rate.AsFrameTime(AtApex).RoundToFrame().Value;
        for(int32 I=0;I<ApexFrame;++I)if(Heights[I]<Low+3.f)Take=I;
        for(int32 I=ApexFrame+1;I<Count;++I)if(Heights[I]<Low+3.f){Land=I;break;}
        return FVector2D(Rate.AsSeconds(FFrameTime(Take)),Rate.AsSeconds(FFrameTime(Land)));
    };
    const auto FrontContact=Contacts(JumpSource,Apex),BackContact=Contacts(BackSource,BackApex);
    UAnimSequence* Jump=Clip(JumpSource,Destination/TEXT("Animations/A_JumpRise"),false,true,FrontContact.X,Apex);
    UAnimSequence* JumpBack=Clip(BackSource,Destination/TEXT("Animations/A_BackJumpRise"),false,true,BackContact.X,BackApex);
    UAnimSequence* Fall=Clip(JumpSource,Destination/TEXT("Animations/A_Airborne"),false,true,Apex,FrontContact.Y);
    UAnimSequence* FallBack=Clip(BackSource,Destination/TEXT("Animations/A_BackAirborne"),false,true,BackApex,BackContact.Y);
    UAnimSequence* Land=Clip(JumpSource,Destination/TEXT("Animations/A_Land"),false,false,FrontContact.Y,FMath::Min(float(JumpSource->GetPlayLength()),float(FrontContact.Y)+.55f),true);
    UAnimSequence* LandBack=Clip(BackSource,Destination/TEXT("Animations/A_BackLand"),false,false,BackContact.Y,-1.f,true);
    const float WalkNominal=GaitSpeed(Walk),RunNominal=GaitSpeed(Run),BackNominal=GaitSpeed(Back);
    UE_LOG(LogTemp,Display,TEXT("GLIST_GAIT_CALIBRATION walk=%.2f run=%.2f back=%.2f jump=%.3f/%.3f/%.3f backJump=%.3f/%.3f/%.3f"),WalkNominal,RunNominal,BackNominal,FrontContact.X,Apex,FrontContact.Y,BackContact.X,BackApex,BackContact.Y);
    auto* Blend=NewAsset<UBlendSpace>(Destination/TEXT("BS_Inmate_Directional2D"));
    Blend->SetSkeleton(Mesh->GetSkeleton());
    for (int32 I=0;I<2;++I)
    {
        FBlendParameter& P=const_cast<FBlendParameter&>(Blend->GetBlendParameter(I));
        P.DisplayName=I==0 ? TEXT("Forward speed cm/s") : TEXT("Right speed cm/s"); P.Min=-280; P.Max=280; P.GridNum=12;
        Blend->InterpolationParam[I].InterpolationTime=.03f;
    }
    Blend->TargetWeightInterpolationSpeedPerSec=0.f;
    Blend->AddSample(Idle,FVector::ZeroVector);
    for (float Radius:{120.f,280.f}) for (int32 I=0;I<8;++I)
    {
        const float Angle=I*45.f, Radians=FMath::DegreesToRadians(Angle);
        UAnimSequence* Anim=FMath::Cos(Radians)<-.5f ? Back : (Radius>200 ? Run : Walk);
        const int32 Index=Blend->AddSample(Anim,FVector(Radius*FMath::Cos(Radians),Radius*FMath::Sin(Radians),0));
        const_cast<FBlendSample&>(Blend->GetBlendSample(Index)).RateScale=1.f;
    }
    Blend->ValidateSampleData(); Blend->ResampleData(); Blend->PostEditChange(); Save(Blend);
    const FString BPPath=Destination/TEXT("ABP_Inmate_Advanced");
    UPackage* Package=CreatePackage(*BPPath);
    auto* BP=Cast<UAnimBlueprint>(FKismetEditorUtilities::CreateBlueprint(UGlistAnimInstance::StaticClass(),Package,*FPackageName::GetLongPackageAssetName(BPPath),BPTYPE_Normal,UAnimBlueprint::StaticClass(),UAnimBlueprintGeneratedClass::StaticClass()));
    check(BP); BP->TargetSkeleton=Mesh->GetSkeleton(); BP->SetPreviewMesh(Mesh); FAssetRegistryModule::AssetCreated(BP);
    TArray<UEdGraph*> AllGraphs; BP->GetAllGraphs(AllGraphs);
    UEdGraph* Graph=nullptr; for (UEdGraph* Candidate:AllGraphs) if (Candidate->GetFName()==TEXT("AnimGraph")) Graph=Candidate;
    check(Graph);
    UAnimGraphNode_Root* Root=nullptr;
    for (UEdGraphNode* N:Graph->Nodes) if (auto* R=Cast<UAnimGraphNode_Root>(N)) Root=R;
    check(Root);
    auto* Machine=Node<UAnimGraphNode_StateMachine>(Graph);
    UAnimationStateMachineGraph* SM=Machine->EditorStateMachineGraph;
    FBlueprintEditorUtils::RenameGraph(SM,TEXT("Movement"));
    auto* Ground=State(SM,TEXT("Grounded"));
    auto* TurnL=State(SM,TEXT("TurnLeft")); auto* TurnR=State(SM,TEXT("TurnRight"));
    auto* Rise=State(SM,TEXT("JumpRise")); auto* RiseBack=State(SM,TEXT("BackJumpRise"));
    auto* Falling=State(SM,TEXT("Falling")); auto* Landing=State(SM,TEXT("Landing"));
    auto* BackFalling=State(SM,TEXT("BackFalling"));auto* BackLanding=State(SM,TEXT("BackLanding"));
    for (UEdGraphNode* N:SM->Nodes) if (auto* Entry=Cast<UAnimStateEntryNode>(N)) SM->GetSchema()->TryCreateConnection(Entry->GetOutputPin(),Ground->GetInputPin());
    auto* Player=Node<UAnimGraphNode_BlendSpacePlayer>(Ground->BoundGraph,[&](auto* N){ N->SetAnimationAsset(Blend); });
    Expose(Player,TEXT("PlayRate"));
    Variable(Ground->BoundGraph,TEXT("ForwardSpeed"),Player,TEXT("X")); Variable(Ground->BoundGraph,TEXT("RightSpeed"),Player,TEXT("Y")); Variable(Ground->BoundGraph,TEXT("PlaybackRate"),Player,TEXT("PlayRate"));
    Connect(Player,TEXT("Pose"),Ground->GetResultNodeInsideState(),TEXT("Result"));
    Sequence(TurnL,Left,false); Sequence(TurnR,Right,false);
    EvaluateSequence(Rise,Jump,TEXT("JumpRiseTime"));EvaluateSequence(RiseBack,JumpBack,TEXT("JumpRiseTime"));
    EvaluateSequence(Falling,Fall,TEXT("JumpFallTime"));EvaluateSequence(BackFalling,FallBack,TEXT("JumpFallTime"));
    EvaluateSequence(Landing,Land,TEXT("JumpLandTime"));EvaluateSequence(BackLanding,LandBack,TEXT("JumpLandTime"));
    Transition(Ground,TurnL,TEXT("bTurnLeft")); Transition(Ground,TurnR,TEXT("bTurnRight"));
    Transition(TurnL,Ground,TEXT("bGround")); Transition(TurnR,Ground,TEXT("bGround")); Transition(TurnL,TurnR,TEXT("bTurnRight")); Transition(TurnR,TurnL,TEXT("bTurnLeft"));
    // Jump direction is decided at take-off by the native animation instance.
    for (UAnimStateNode* S:{Ground,TurnL,TurnR,Landing,BackLanding})
    {
        Transition(S,Rise,TEXT("bJumpForward"),.06f);
        Transition(S,RiseBack,TEXT("bJumpBackward"),.06f);
        Transition(S,Falling,TEXT("bFallingForward"),.08f);
        Transition(S,BackFalling,TEXT("bFallingBackward"),.08f);
    }
    Transition(Rise,Falling,TEXT("bFallingForward"),.06f); Transition(RiseBack,BackFalling,TEXT("bFallingBackward"),.06f);
    for(UAnimStateNode* S:{Rise,RiseBack,Falling,BackFalling}){Transition(S,Landing,TEXT("bLandingForward"),.06f);Transition(S,BackLanding,TEXT("bLandingBackward"),.06f);}
    Transition(Landing,Ground,TEXT("bGround"),.22f);Transition(BackLanding,Ground,TEXT("bGround"),.22f);
    auto* ToCS=Node<UAnimGraphNode_LocalToComponentSpace>(Graph); Connect(Machine,TEXT("Pose"),ToCS,TEXT("LocalPose"));
    UEdGraphNode* Last=AddBoneControl(Graph,ToCS,TEXT("mixamorig_Hips"),TEXT("PelvisTranslation"),true);
    Last=AddBoneControl(Graph,Last,TEXT("mixamorig_Hips"),TEXT("PelvisRotation"));
    const FName Bones[]={TEXT("mixamorig_Spine"),TEXT("mixamorig_Spine1"),TEXT("mixamorig_Spine2"),TEXT("mixamorig_Neck"),TEXT("mixamorig_Head")};
    const FName Values[]={TEXT("SpineRotation"),TEXT("Spine1Rotation"),TEXT("Spine2Rotation"),TEXT("NeckRotation"),TEXT("HeadRotation")};
    for (int32 I=0;I<5;++I) Last=AddBoneControl(Graph,Last,Bones[I],Values[I]);
    auto* GroundFeet=Node<UAnimGraphNode_GlistGroundFeet>(Graph);
    Connect(Last,TEXT("ComponentPose"),GroundFeet,TEXT("ComponentPose")); Last=GroundFeet;
    auto* ToLocal=Node<UAnimGraphNode_ComponentToLocalSpace>(Graph); Connect(Last,TEXT("ComponentPose"),ToLocal,TEXT("ComponentPose")); Connect(ToLocal,TEXT("LocalPose"),Root,TEXT("Result"));
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    FCompilerResultsLog Log;
    FKismetEditorUtilities::CompileBlueprint(BP,EBlueprintCompileOptions::None,&Log);
    if (Log.NumErrors>0) return FString::Printf(TEXT("ERROR: animation blueprint compile: %d"),Log.NumErrors);
    const auto& Ref=Mesh->GetRefSkeleton();
    int32 FootIndex=Ref.FindBoneIndex(TEXT("mixamorig_LeftFoot"));
    FTransform ReferenceFoot=FTransform::Identity;
    while (FootIndex!=INDEX_NONE) { ReferenceFoot=ReferenceFoot*Ref.GetRefBonePose()[FootIndex]; FootIndex=Ref.GetParentIndex(FootIndex); }
    auto* AnimDefaults=CastChecked<UGlistAnimInstance>(BP->GeneratedClass->GetDefaultObject());
    AnimDefaults->SoleHeight=FMath::Clamp(float(ReferenceFoot.GetLocation().Z),2.f,18.f);
    AnimDefaults->RiseClipLength=Jump->GetPlayLength();AnimDefaults->FallClipLength=Fall->GetPlayLength();AnimDefaults->LandClipLength=Land->GetPlayLength();
    AnimDefaults->BackRiseClipLength=JumpBack->GetPlayLength();AnimDefaults->BackFallClipLength=FallBack->GetPlayLength();AnimDefaults->BackLandClipLength=LandBack->GetPlayLength();
    // Animation curves live in the new clips; preserve the source rig when reusing an existing pawn.
    if(bCreatePawnAssets)Save(Mesh->GetSkeleton());
    Save(BP);
    if(!bCreatePawnAssets)return TEXT("SUCCESS: calibrated gait and velocity-driven forward/backward jump phases; existing pawn preserved");
    const FString CharacterPath=Destination/TEXT("BP_Inmate_Advanced");
    auto* CharacterBP=FKismetEditorUtilities::CreateBlueprint(AGlistCharacter::StaticClass(),CreatePackage(*CharacterPath),*FPackageName::GetLongPackageAssetName(CharacterPath),BPTYPE_Normal,UBlueprint::StaticClass(),UBlueprintGeneratedClass::StaticClass());
    FKismetEditorUtilities::CompileBlueprint(CharacterBP);
    auto* Character=CastChecked<AGlistCharacter>(CharacterBP->GeneratedClass->GetDefaultObject());
    Character->GetMesh()->SetSkeletalMeshAsset(Mesh); Character->GetMesh()->SetAnimInstanceClass(BP->GeneratedClass); Save(CharacterBP);
    const FString ModePath=Destination/TEXT("BP_GlistGameMode_Advanced");
    auto* Mode=FKismetEditorUtilities::CreateBlueprint(AGlistCoopGameMode::StaticClass(),CreatePackage(*ModePath),*FPackageName::GetLongPackageAssetName(ModePath),BPTYPE_Normal,UBlueprint::StaticClass(),UBlueprintGeneratedClass::StaticClass());
    FKismetEditorUtilities::CompileBlueprint(Mode); CastChecked<AGameModeBase>(Mode->GeneratedClass->GetDefaultObject())->DefaultPawnClass=CharacterBP->GeneratedClass; Save(Mode);
    return FString::Printf(TEXT("SUCCESS: %d blend samples, 7 movement states, 2 leg IK chains; %s"),Blend->GetNumberOfBlendSamples(),*CharacterPath);
}

FString UGlistLocomotionBuilder::UpgradeFootPlacement(const FString& AnimBlueprintPath)
{
    auto* BP=LoadObject<UAnimBlueprint>(nullptr,*AnimBlueprintPath);
    if(!BP) return TEXT("ERROR: missing animation blueprint");
    TArray<UEdGraph*> Graphs; BP->GetAllGraphs(Graphs);
    UEdGraph* Graph=nullptr;
    for(auto* G:Graphs) if(G->GetFName()==TEXT("AnimGraph")) Graph=G;
    if(!Graph) return TEXT("ERROR: missing AnimGraph");
    UAnimGraphNode_ModifyBone* Head=nullptr;
    UAnimGraphNode_ComponentToLocalSpace* ToLocal=nullptr;
    TArray<UEdGraphNode*> Remove;
    for(UEdGraphNode* N:Graph->Nodes)
    {
        if(auto* M=Cast<UAnimGraphNode_ModifyBone>(N))
        {
            if(M->Node.BoneToModify.BoneName==TEXT("mixamorig_Head")) Head=M;
            if(M->Node.BoneToModify.BoneName==TEXT("mixamorig_LeftFoot") || M->Node.BoneToModify.BoneName==TEXT("mixamorig_RightFoot")) Remove.Add(N);
        }
        if(auto* L=Cast<UAnimGraphNode_ComponentToLocalSpace>(N)) ToLocal=L;
        if(Cast<UAnimGraphNode_TwoBoneIK>(N)||Cast<UAnimGraphNode_GlistGroundFeet>(N)) Remove.Add(N);
    }
    if(!Head||!ToLocal) return TEXT("ERROR: unexpected pose graph; no changes made");
    BP->Modify();
    for(auto* N:Remove) { N->BreakAllNodeLinks(); Graph->RemoveNode(N); }
    Pin(Head,TEXT("ComponentPose"),EGPD_Output)->BreakAllPinLinks();
    Pin(ToLocal,TEXT("ComponentPose"),EGPD_Input)->BreakAllPinLinks();
    auto* GroundFeet=Node<UAnimGraphNode_GlistGroundFeet>(Graph);
    Connect(Head,TEXT("ComponentPose"),GroundFeet,TEXT("ComponentPose"));
    Connect(GroundFeet,TEXT("ComponentPose"),ToLocal,TEXT("ComponentPose"));
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    FCompilerResultsLog Log;
    FKismetEditorUtilities::CompileBlueprint(BP,EBlueprintCompileOptions::None,&Log);
    if(Log.NumErrors) return FString::Printf(TEXT("ERROR: %d blueprint compile errors"),Log.NumErrors);
    Save(BP);
    return TEXT("SUCCESS: replaced solved-pose feedback with bounded current-pose terrain IK; character and world untouched");
}

FString UGlistLocomotionBuilder::AddPullUpAnimation(const FString& AnimBlueprintPath, UAnimSequence* Hang)
{
    auto* BP = LoadObject<UAnimBlueprint>(nullptr, *AnimBlueprintPath);
    if (!BP || !Hang || Hang->GetSkeleton() != BP->TargetSkeleton)
        return TEXT("ERROR: missing animation blueprint or incompatible hang animation");

    TArray<UEdGraph*> Graphs;
    BP->GetAllGraphs(Graphs);
    UEdGraph* Graph = nullptr;
    for (auto* Candidate : Graphs)
        if (Candidate->GetFName() == TEXT("AnimGraph")) Graph = Candidate;
    if (!Graph) return TEXT("ERROR: missing AnimGraph");

    UAnimGraphNode_Root* Root = nullptr;
    for (UEdGraphNode* Existing : Graph->Nodes)
    {
        if (auto* Result = Cast<UAnimGraphNode_Root>(Existing)) Root = Result;
        if (Cast<UAnimGraphNode_GlistPullUp>(Existing)) return TEXT("SUCCESS: pull-up branch already present");
    }
    if (!Root) return TEXT("ERROR: missing output pose");
    UEdGraphPin* ResultPin = Pin(Root, TEXT("Result"), EGPD_Input);
    if (ResultPin->LinkedTo.Num() != 1) return TEXT("ERROR: unexpected output pose links");
    UEdGraphPin* LocomotionPin = ResultPin->LinkedTo[0];

    BP->Modify();
    auto* Pose = Node<UAnimGraphNode_SequencePlayer>(Graph, [Hang](auto* Player)
    {
        Player->Node.SetSequence(Hang);
        Player->Node.SetLoopAnimation(true);
    });
    auto* ToCS = Node<UAnimGraphNode_LocalToComponentSpace>(Graph);
    auto* Hands = Node<UAnimGraphNode_GlistPullUp>(Graph);
    auto* ToLocal = Node<UAnimGraphNode_ComponentToLocalSpace>(Graph);
    auto* Blend = Node<UAnimGraphNode_BlendListByBool>(Graph);

    Connect(Pose, TEXT("Pose"), ToCS, TEXT("LocalPose"));
    Connect(ToCS, TEXT("ComponentPose"), Hands, TEXT("ComponentPose"));
    Connect(Hands, TEXT("ComponentPose"), ToLocal, TEXT("ComponentPose"));
    Connect(ToLocal, TEXT("LocalPose"), Blend, TEXT("BlendPose_0"));
    Variable(Graph, TEXT("bOnPullUpBar"), Blend, TEXT("bActiveValue"));
    const UEdGraphSchema* Schema = Graph->GetSchema();
    Schema->TrySetDefaultValue(*Pin(Blend, TEXT("BlendTime_0"), EGPD_Input), TEXT("0.12"));
    Schema->TrySetDefaultValue(*Pin(Blend, TEXT("BlendTime_1"), EGPD_Input), TEXT("0.24"));
    ResultPin->BreakAllPinLinks();
    check(Schema->TryCreateConnection(LocomotionPin, Pin(Blend, TEXT("BlendPose_1"), EGPD_Input)));
    Connect(Blend, TEXT("Pose"), Root, TEXT("Result"));

    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    FCompilerResultsLog Log;
    FKismetEditorUtilities::CompileBlueprint(BP, EBlueprintCompileOptions::None, &Log);
    if (Log.NumErrors) return FString::Printf(TEXT("ERROR: %d blueprint compile errors"), Log.NumErrors);
    Save(BP);
    return TEXT("SUCCESS: added blended hang animation and fixed hand targets");
}

FString UGlistLocomotionBuilder::TuneInmateGait(const FString& BlendSpacePath,float WalkSpeed,float SprintSpeed,float WalkRate,float RunRate)
{
    auto* Blend=LoadObject<UBlendSpace>(nullptr,*BlendSpacePath);
    if(!Blend||WalkSpeed<=0||SprintSpeed<=WalkSpeed||WalkRate<=0||RunRate<=0)return TEXT("ERROR: invalid blend space or gait parameters");
    Blend->Modify();
    float Largest=0.f;for(int32 I=0;I<Blend->GetNumberOfBlendSamples();++I)Largest=FMath::Max(Largest,float(Blend->GetBlendSample(I).SampleValue.Size2D()));
    for(int32 I=0;I<Blend->GetNumberOfBlendSamples();++I)
    {
        auto& Sample=const_cast<FBlendSample&>(Blend->GetBlendSample(I));
        const float OldRadius=Sample.SampleValue.Size2D();
        if(OldRadius<1.f){Sample.RateScale=1.f;continue;}
        Sample.SampleValue=Sample.SampleValue.GetSafeNormal()*(OldRadius>Largest*.8f?SprintSpeed:WalkSpeed);
        Sample.RateScale=Sample.Animation&&Sample.Animation->GetName().Contains(TEXT("Running"))?RunRate:WalkRate;
    }
    for(int32 I=0;I<2;++I){auto& P=const_cast<FBlendParameter&>(Blend->GetBlendParameter(I));P.Min=-SprintSpeed;P.Max=SprintSpeed;}
    Blend->ValidateSampleData();Blend->ResampleData();Blend->PostEditChange();Save(Blend);
    return FString::Printf(TEXT("SUCCESS: walk=%.0f run=%.0f cadence=%.2f/%.2f; jump states untouched"),WalkSpeed,SprintSpeed,WalkRate,RunRate);
}

FString UGlistLocomotionBuilder::AddInmateCrouch(const FString& AnimBlueprintPath,const TMap<FName,UAnimSequence*>& Clips,const FString& Destination,float CrouchSpeed)
{
    auto* BP=LoadObject<UAnimBlueprint>(nullptr,*AnimBlueprintPath);
    if(!BP||CrouchSpeed<=0)return TEXT("ERROR: missing animation blueprint");
    const TCHAR* Names[]={TEXT("CrouchIdle"),TEXT("CrouchForward"),TEXT("CrouchLeft"),TEXT("CrouchRight"),TEXT("CrouchBackward")};
    for(auto* Name:Names)if(!Clips.Contains(FName(Name))||!Clips[FName(Name)])return TEXT("ERROR: missing crouch clip ")+FString(Name);
    TArray<UEdGraph*> Graphs;BP->GetAllGraphs(Graphs);UAnimationStateMachineGraph* SM=nullptr;
    TArray<UAnimStateNode*> GroundStates;UAnimStateNode* Ground=nullptr,*Fall=nullptr,*BackFall=nullptr;
    for(auto* G:Graphs)if(auto* Machine=Cast<UAnimationStateMachineGraph>(G))if(Machine->GetFName()==TEXT("Movement"))SM=Machine;
    if(!SM)return TEXT("ERROR: missing Movement state machine");
    for(UEdGraphNode* N:SM->Nodes)if(auto* StateNode=Cast<UAnimStateNode>(N))
    {
        const FString Name=StateNode->BoundGraph->GetName();
        if(Name==TEXT("Crouched"))return TEXT("ERROR: crouch already installed");
        if(Name==TEXT("Grounded"))Ground=StateNode;
        if(Name==TEXT("Falling"))Fall=StateNode;
        if(Name==TEXT("BackFalling"))BackFall=StateNode;
        if(Name==TEXT("Grounded")||Name==TEXT("TurnLeft")||Name==TEXT("TurnRight")||Name==TEXT("Landing")||Name==TEXT("BackLanding"))GroundStates.Add(StateNode);
    }
    if(!Ground||!Fall||!BackFall)return TEXT("ERROR: unexpected state machine");
    auto* Defaults=CastChecked<UGlistAnimInstance>(BP->GeneratedClass->GetDefaultObject());const float Sole=Defaults->SoleHeight;
    auto Prepare=[&](FName Name)
    {
        UAnimSequence* Source=Clips[Name];const auto* Model=Source->GetDataModel();const int32 Count=Model->GetNumberOfKeys();const auto Rate=Model->GetFrameRate();
        int32 First=Name==TEXT("CrouchIdle")?60:10,Last=Count-1;First=FMath::Min(First,Count-2);
        if(Name!=TEXT("CrouchIdle"))
        {
            // Choose a matching full stride after the generated clip's entry motion, not its standing lead-in.
            const FName Bones[]={TEXT("mixamorig_LeftUpLeg"),TEXT("mixamorig_RightUpLeg"),TEXT("mixamorig_LeftLeg"),TEXT("mixamorig_RightLeg"),TEXT("mixamorig_LeftFoot"),TEXT("mixamorig_RightFoot")};
            double Best=DBL_MAX;
            for(int32 I=10;I<Count-24;++I)for(int32 J=I+24;J<Count;++J)
            {
                double Cost=0;
                for(FName Bone:Bones){auto A=Model->GetBoneTrackTransform(Bone,FFrameNumber(I));auto B=Model->GetBoneTrackTransform(Bone,FFrameNumber(J));Cost+=FMath::Square(A.GetRotation().AngularDistance(B.GetRotation()));}
                const FName Root=Source->GetSkeleton()->GetReferenceSkeleton().GetBoneName(0);
                Cost+=FMath::Square((Model->GetBoneTrackTransform(Root,FFrameNumber(I)).GetLocation().Z-Model->GetBoneTrackTransform(Root,FFrameNumber(J)).GetLocation().Z)/10.);
                if(Cost<Best){Best=Cost;First=I;Last=J;}
            }
        }
        auto* Result=Clip(Source,Destination/(TEXT("A_")+Name.ToString()),true,false,Rate.AsSeconds(FFrameTime(First)),Rate.AsSeconds(FFrameTime(Last)));
        auto& Controller=Result->GetController();Controller.OpenBracket(NSLOCTEXT("Glist","CrouchLoop","Prepare grounded crouch loop"));
        const auto* Data=Result->GetDataModel();const auto& Ref=Result->GetSkeleton()->GetReferenceSkeleton();const int32 Keys=Data->GetNumberOfKeys();
        for(int32 Bone=0;Bone<Ref.GetNum();++Bone)
        {
            const FName BoneName=Ref.GetBoneName(Bone);if(!Data->IsValidBoneTrackName(BoneName))continue;
            TArray<FTransform> Full;Data->GetBoneTrackTransforms(BoneName,Full);TArray<FVector3f> P,S;TArray<FQuat4f> Q;
            for(int32 I=0;I<Full.Num();++I){FTransform Key=Full[I];if(I>=Keys-4)Key.Blend(Full[I],Full[0],float(I-(Keys-4)+1)/4.f);P.Add(FVector3f(Key.GetLocation()));Q.Add(FQuat4f(Key.GetRotation()));S.Add(FVector3f(Key.GetScale3D()));}
            Controller.SetBoneTrackKeys(BoneName,P,Q,S);
        }
        // Generated directional clips have different vertical drift. Ground the actual pose, preserving knee bends.
        TArray<float> Height;for(int32 I=0;I<Keys;++I)Height.Add(FMath::Min(float(BoneCS(Result,TEXT("mixamorig_LeftFoot"),I).GetLocation().Z),float(BoneCS(Result,TEXT("mixamorig_RightFoot"),I).GetLocation().Z)));
        const FName Root=Ref.GetBoneName(0);TArray<FTransform> Full;Data->GetBoneTrackTransforms(Root,Full);TArray<FVector3f> P,S;TArray<FQuat4f> Q;
        for(int32 I=0;I<Full.Num();++I){FVector Location=Full[I].GetLocation();Location.Z+=Sole-Height[I];P.Add(FVector3f(Location));Q.Add(FQuat4f(Full[I].GetRotation()));S.Add(FVector3f(Full[I].GetScale3D()));}
        Controller.SetBoneTrackKeys(Root,P,Q,S);Controller.CloseBracket();FootCurves(Result,false);Result->PostEditChange();Save(Result);
        UE_LOG(LogTemp,Display,TEXT("GLIST_CROUCH_CLIP name=%s frames=%d..%d length=%.3f rate=1.0"),*Name.ToString(),First,Last,Result->GetPlayLength());return Result;
    };
    auto* Blend=NewAsset<UBlendSpace>(Destination/TEXT("BS_CrouchDirectional"));Blend->SetSkeleton(BP->TargetSkeleton);
    for(int32 I=0;I<2;++I){auto& P=const_cast<FBlendParameter&>(Blend->GetBlendParameter(I));P.Min=-CrouchSpeed;P.Max=CrouchSpeed;P.GridNum=8;P.DisplayName=I==0?TEXT("Forward cm/s"):TEXT("Right cm/s");Blend->InterpolationParam[I].InterpolationTime=.06f;}
    Blend->AddSample(Prepare(TEXT("CrouchIdle")),FVector::ZeroVector);
    Blend->AddSample(Prepare(TEXT("CrouchForward")),FVector(CrouchSpeed,0,0));Blend->AddSample(Prepare(TEXT("CrouchBackward")),FVector(-CrouchSpeed,0,0));
    Blend->AddSample(Prepare(TEXT("CrouchLeft")),FVector(0,-CrouchSpeed,0));Blend->AddSample(Prepare(TEXT("CrouchRight")),FVector(0,CrouchSpeed,0));
    Blend->ValidateSampleData();Blend->ResampleData();Blend->PostEditChange();Save(Blend);
    BP->Modify();auto* Crouched=State(SM,TEXT("Crouched"));auto* Player=Node<UAnimGraphNode_BlendSpacePlayer>(Crouched->BoundGraph,[&](auto* N){N->SetAnimationAsset(Blend);});
    Variable(Crouched->BoundGraph,TEXT("ForwardSpeed"),Player,TEXT("X"));Variable(Crouched->BoundGraph,TEXT("RightSpeed"),Player,TEXT("Y"));Connect(Player,TEXT("Pose"),Crouched->GetResultNodeInsideState(),TEXT("Result"));
    for(auto* S:GroundStates)Transition(S,Crouched,TEXT("bCrouched"),.18f);
    Transition(Crouched,Ground,TEXT("bGround"),.18f);Transition(Crouched,Fall,TEXT("bFallingForward"),.1f);Transition(Crouched,BackFall,TEXT("bFallingBackward"),.1f);
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);FCompilerResultsLog Log;FKismetEditorUtilities::CompileBlueprint(BP,EBlueprintCompileOptions::None,&Log);
    if(Log.NumErrors)return FString::Printf(TEXT("ERROR: crouch graph compile errors=%d"),Log.NumErrors);
    Save(BP);return TEXT("SUCCESS: Ctrl crouch idle and four real directional clips, original playback speed");
}

FString UGlistLocomotionBuilder::UpdateMischiefOwnMotions(const FString& AnimBlueprintPath,const TMap<FName,UAnimSequence*>& Clips,const FString& Destination)
{
    auto* BP=LoadObject<UAnimBlueprint>(nullptr,*AnimBlueprintPath);
    if(!BP)return TEXT("ERROR: missing girl animation blueprint");
    const FString Folder=FPackageName::GetLongPackagePath(BP->GetOutermost()->GetName());
    auto* Gait=LoadObject<UBlendSpace>(nullptr,*(Folder/TEXT("BS_Inmate_Directional2D")));
    auto* Crouch=LoadObject<UBlendSpace>(nullptr,*(Folder/TEXT("Crouch/BS_CrouchDirectional")));
    if(!Gait||!Crouch)return TEXT("ERROR: missing girl blend spaces");
    for(FName Name:{FName(TEXT("Running")),FName(TEXT("CrouchForward")),FName(TEXT("CrouchLeft")),FName(TEXT("CrouchRight"))})
        if(!Clips.Contains(Name)||!Clips[Name]||Clips[Name]->GetSkeleton()!=BP->TargetSkeleton)return TEXT("ERROR: incompatible source ")+Name.ToString();
    UAnimationStateMachineGraph* SM=nullptr;TArray<UEdGraph*> Graphs;BP->GetAllGraphs(Graphs);
    for(auto* G:Graphs)if(auto* M=Cast<UAnimationStateMachineGraph>(G))if(M->GetFName()==TEXT("Movement"))SM=M;
    if(!SM)return TEXT("ERROR: missing movement graph");
    UAnimStateNode* Ground=nullptr,*Crouched=nullptr,*Fall=nullptr,*BackFall=nullptr;
    for(UEdGraphNode* N:SM->Nodes)if(auto* S=Cast<UAnimStateNode>(N))
    {
        const FString Name=S->BoundGraph->GetName();
        if(Name==TEXT("CrouchEnter")||Name==TEXT("CrouchExit"))return TEXT("ERROR: own motions already installed");
        if(Name==TEXT("Grounded"))Ground=S;if(Name==TEXT("Crouched"))Crouched=S;
        if(Name==TEXT("Falling"))Fall=S;if(Name==TEXT("BackFalling"))BackFall=S;
    }
    if(!Ground||!Crouched||!Fall||!BackFall)return TEXT("ERROR: unexpected movement states");
    auto* Defaults=CastChecked<UGlistAnimInstance>(BP->GeneratedClass->GetDefaultObject());const float Sole=Defaults->SoleHeight;
    const auto& Ref=BP->TargetSkeleton->GetReferenceSkeleton();
    auto SealAndGround=[&](UAnimSequence* Anim)
    {
        auto& Controller=Anim->GetController();Controller.OpenBracket(NSLOCTEXT("Glist","OwnCrouchLoop","Ground and close own crouch stride"));
        const auto* Data=Anim->GetDataModel();const int32 Count=Data->GetNumberOfKeys();
        for(int32 B=0;B<Ref.GetNum();++B)
        {
            const FName Bone=Ref.GetBoneName(B);if(!Data->IsValidBoneTrackName(Bone))continue;
            TArray<FTransform> Full;Data->GetBoneTrackTransforms(Bone,Full);TArray<FVector3f> P,S;TArray<FQuat4f> Q;
            for(int32 I=0;I<Count;++I){FTransform Key=Full[I];if(I>=Count-4)Key.Blend(Full[I],Full[0],FMath::SmoothStep(0.f,1.f,float(I-(Count-4)+1)/4));P.Add(FVector3f(Key.GetLocation()));Q.Add(FQuat4f(Key.GetRotation()));S.Add(FVector3f(Key.GetScale3D()));}
            Controller.SetBoneTrackKeys(Bone,P,Q,S);
        }
        TArray<float> Height;for(int32 I=0;I<Count;++I)Height.Add(FMath::Min(float(BoneCS(Anim,TEXT("mixamorig_LeftFoot"),I).GetLocation().Z),float(BoneCS(Anim,TEXT("mixamorig_RightFoot"),I).GetLocation().Z)));
        const FName Root=Ref.GetBoneName(0);TArray<FTransform> Full;Data->GetBoneTrackTransforms(Root,Full);TArray<FVector3f> P,S;TArray<FQuat4f> Q;
        for(int32 I=0;I<Count;++I){auto Location=Full[I].GetLocation();Location.Z+=Sole-Height[I];P.Add(FVector3f(Location));Q.Add(FQuat4f(Full[I].GetRotation()));S.Add(FVector3f(Full[I].GetScale3D()));}
        Controller.SetBoneTrackKeys(Root,P,Q,S);Controller.CloseBracket();Anim->RateScale=1;FootCurves(Anim,false);Anim->PostEditChange();Save(Anim);
    };
    auto Prepare=[&](FName Name)
    {
        auto* Source=Clips[Name];const auto* Model=Source->GetDataModel();const int32 Count=Model->GetNumberOfKeys();const auto Rate=Model->GetFrameRate();int32 First=0,Last=Count-1;double Best=DBL_MAX;
        for(int32 I=0;I<Count-24;++I)for(int32 J=I+24;J<Count;++J)
        {
            double Cost=0;
            for(FName Bone:{FName(TEXT("mixamorig_LeftUpLeg")),FName(TEXT("mixamorig_RightUpLeg")),FName(TEXT("mixamorig_LeftLeg")),FName(TEXT("mixamorig_RightLeg")),FName(TEXT("mixamorig_LeftFoot")),FName(TEXT("mixamorig_RightFoot"))})
                Cost+=FMath::Square(Model->GetBoneTrackTransform(Bone,FFrameNumber(I)).GetRotation().AngularDistance(Model->GetBoneTrackTransform(Bone,FFrameNumber(J)).GetRotation()));
            Cost+=FMath::Square((BoneCS(Source,Ref.GetBoneName(0),I).GetLocation().Z-BoneCS(Source,Ref.GetBoneName(0),J).GetLocation().Z)/10.);
            if(Cost<Best){Best=Cost;First=I;Last=J;}
        }
        auto* Result=Clip(Source,Destination/(TEXT("A_")+Name.ToString()),true,false,Rate.AsSeconds(FFrameTime(First)),Rate.AsSeconds(FFrameTime(Last)));
        SealAndGround(Result);UE_LOG(LogTemp,Display,TEXT("MISCHIEF_OWN_CROUCH %s frames=%d..%d length=%.3f"),*Name.ToString(),First,Last,Result->GetPlayLength());return Result;
    };
    auto* Forward=Prepare(TEXT("CrouchForward"));auto* Left=Prepare(TEXT("CrouchLeft"));auto* Right=Prepare(TEXT("CrouchRight"));
    auto* Run=Clip(Clips[TEXT("Running")],Destination/TEXT("A_Running"));Run->RateScale=1;Save(Run);
    // Author a quiet two-foot support pose from her own crouch rather than freezing a mid-step.
    int32 Support=0;float Best=BIG_NUMBER;
    for(int32 I=0;I<Forward->GetDataModel()->GetNumberOfKeys();++I)
    {
        const float Diff=FMath::Abs(BoneCS(Forward,TEXT("mixamorig_LeftFoot"),I).GetLocation().Z-BoneCS(Forward,TEXT("mixamorig_RightFoot"),I).GetLocation().Z);
        if(Diff<Best){Best=Diff;Support=I;}
    }
    auto Snapshot=[&](UAnimSequence* A,int32 Frame){TArray<FTransform> Pose;for(int32 I=0;I<Ref.GetNum();++I){const FName B=Ref.GetBoneName(I);Pose.Add(A->GetDataModel()->IsValidBoneTrackName(B)?A->GetDataModel()->GetBoneTrackTransform(B,FFrameNumber(Frame)):Ref.GetRefBonePose()[I]);}return Pose;};
    auto* Idle=Clip(Forward,Destination/TEXT("A_CrouchIdleAuthored"),true);
    const auto CrouchPose=Snapshot(Forward,Support);
    {
        auto& Controller=Idle->GetController();Controller.OpenBracket(NSLOCTEXT("Glist","CrouchBreathing","Author supported crouch idle"));Controller.SetFrameRate(FFrameRate(30,1));Controller.SetNumberOfFrames(FFrameNumber(60));
        for(int32 B=0;B<Ref.GetNum();++B)
        {
            const FName Bone=Ref.GetBoneName(B);TArray<FVector3f> P,S;TArray<FQuat4f> Q;
            for(int32 F=0;F<=60;++F){auto Pose=CrouchPose[B];if(Bone==TEXT("mixamorig_Spine1"))Pose.ConcatenateRotation(FRotator(0,0,.35f*FMath::Sin(2.f*PI*F/60.f)).Quaternion());P.Add(FVector3f(Pose.GetLocation()));Q.Add(FQuat4f(Pose.GetRotation()));S.Add(FVector3f(Pose.GetScale3D()));}
            Controller.SetBoneTrackKeys(Bone,P,Q,S);
        }
        Controller.CloseBracket();FootCurves(Idle,false);Idle->PostEditChange();Save(Idle);
    }
    UAnimSequence* StandingIdle=nullptr;for(int32 I=0;I<Gait->GetNumberOfBlendSamples();++I)if(Gait->GetBlendSample(I).SampleValue.IsNearlyZero())StandingIdle=Gait->GetBlendSample(I).Animation;
    if(!StandingIdle)return TEXT("ERROR: missing standing idle");
    const auto StandPose=Snapshot(StandingIdle,0);const auto LowPose=Snapshot(Idle,0);
    auto ToComponent=[&](const TArray<FTransform>& Local){TArray<FTransform> CS;CS.SetNum(Local.Num());for(int32 I=0;I<Local.Num();++I){const int32 Parent=Ref.GetParentIndex(I);CS[I]=Parent==INDEX_NONE?Local[I]:Local[I]*CS[Parent];}return CS;};
    const auto StandCS=ToComponent(StandPose),LowCS=ToComponent(LowPose);
    auto AuthorTransition=[&](const FString& Name,bool Reverse)
    {
        auto* Anim=Clip(StandingIdle,Destination/Name,true);auto& Controller=Anim->GetController();Controller.OpenBracket(NSLOCTEXT("Glist","CrouchTransition","Author eased stance transition with planted feet"));Controller.SetFrameRate(FFrameRate(30,1));constexpr int32 Frames=12;Controller.SetNumberOfFrames(FFrameNumber(Frames));
        TArray<TArray<FTransform>> Poses;
        for(int32 F=0;F<=Frames;++F)
        {
            const float T=FMath::SmoothStep(0.f,1.f,float(F)/Frames),Alpha=Reverse?1-T:T;TArray<FTransform> Local;
            for(int32 B=0;B<Ref.GetNum();++B){FTransform P;P.Blend(StandPose[B],LowPose[B],Alpha);Local.Add(P);}
            auto CS=ToComponent(Local);
            for(const FString Side:{FString(TEXT("Left")),FString(TEXT("Right"))})
            {
                const int32 Thigh=Ref.FindBoneIndex(FName(*(TEXT("mixamorig_")+Side+TEXT("UpLeg")))),Leg=Ref.FindBoneIndex(FName(*(TEXT("mixamorig_")+Side+TEXT("Leg")))),Foot=Ref.FindBoneIndex(FName(*(TEXT("mixamorig_")+Side+TEXT("Foot"))));
                FTransform A=CS[Thigh],B=CS[Leg],C=CS[Foot];const FQuat FootRotation=C.GetRotation();
                const FVector Axis=(LowCS[Foot].GetLocation()-LowCS[Thigh].GetLocation()).GetSafeNormal();
                const FVector ToKnee=LowCS[Leg].GetLocation()-LowCS[Thigh].GetLocation();const FVector Bend=(ToKnee-FVector::DotProduct(ToKnee,Axis)*Axis).GetSafeNormal();
                const FVector Target=FMath::Lerp(StandCS[Foot].GetLocation(),LowCS[Foot].GetLocation(),Alpha);
                AnimationCore::SolveTwoBoneIK(A,B,C,A.GetLocation()+Bend*100.f,Target,false,1.,1.);C.SetRotation(FootRotation);
                Local[Thigh]=A.GetRelativeTransform(CS[Ref.GetParentIndex(Thigh)]);Local[Leg]=B.GetRelativeTransform(A);Local[Foot]=C.GetRelativeTransform(B);
            }
            Poses.Add(Local);
        }
        for(int32 B=0;B<Ref.GetNum();++B){TArray<FVector3f> P,S;TArray<FQuat4f> Q;for(const auto& Pose:Poses){P.Add(FVector3f(Pose[B].GetLocation()));Q.Add(FQuat4f(Pose[B].GetRotation()));S.Add(FVector3f(Pose[B].GetScale3D()));}Controller.SetBoneTrackKeys(Ref.GetBoneName(B),P,Q,S);}
        Controller.CloseBracket();FootCurves(Anim,false);Anim->PostEditChange();Save(Anim);return Anim;
    };
    auto* EnterClip=AuthorTransition(TEXT("A_CrouchEnterAuthored"),false);auto* ExitClip=AuthorTransition(TEXT("A_CrouchExitAuthored"),true);
    // Replace only girl's run samples, retaining the owner's walk/run radii and playback rates.
    int32 ReplacedRun=0;Gait->Modify();Crouch->Modify();
    for(int32 I=0;I<Gait->GetNumberOfBlendSamples();++I){auto& Sample=const_cast<FBlendSample&>(Gait->GetBlendSample(I));if(Sample.Animation&&Sample.Animation->GetName().Contains(TEXT("Running"))){Sample.Animation=Run;Sample.RateScale=1;++ReplacedRun;}}
    for(int32 I=0;I<Crouch->GetNumberOfBlendSamples();++I)
    {
        auto& Sample=const_cast<FBlendSample&>(Crouch->GetBlendSample(I));const FVector V=Sample.SampleValue;
        if(V.IsNearlyZero())Sample.Animation=Idle;else if(V.X>1)Sample.Animation=Forward;else if(V.Y< -1)Sample.Animation=Left;else if(V.Y>1)Sample.Animation=Right;
        Sample.RateScale=1;
    }
    for(auto* Blend:{Gait,Crouch}){Blend->ValidateSampleData();Blend->ResampleData();Blend->PostEditChange();Save(Blend);}
    BP->Modify();auto* Enter=State(SM,TEXT("CrouchEnter"));auto* Exit=State(SM,TEXT("CrouchExit"));Sequence(Enter,EnterClip,false);Sequence(Exit,ExitClip,false);
    const auto Nodes=SM->Nodes;
    for(UEdGraphNode* N:Nodes)if(auto* T=Cast<UAnimStateTransitionNode>(N))
    {
        auto* From=Cast<UAnimStateNode>(T->GetPreviousState());auto* To=Cast<UAnimStateNode>(T->GetNextState());
        if(To==Crouched&&From!=Enter){T->GetInputPin()->BreakAllPinLinks();T->GetOutputPin()->BreakAllPinLinks();T->CreateConnections(From,Enter);T->CrossfadeDuration=.10f;}
        else if(From==Crouched&&To==Ground){T->GetInputPin()->BreakAllPinLinks();T->GetOutputPin()->BreakAllPinLinks();T->CreateConnections(Crouched,Exit);T->CrossfadeDuration=.10f;}
    }
    auto Automatic=[&](UAnimStateNode* From,UAnimStateNode* To)
    {
        auto* T=Node<UAnimStateTransitionNode>(SM);T->CreateConnections(From,To);T->CrossfadeDuration=.08f;T->BlendMode=EAlphaBlendOption::HermiteCubic;T->bAutomaticRuleBasedOnSequencePlayerInState=true;T->AutomaticRuleTriggerTime=-1.f;
    };
    Automatic(Enter,Crouched);Automatic(Exit,Ground);Transition(Enter,Exit,TEXT("bGround"),.15f);Transition(Exit,Enter,TEXT("bCrouched"),.15f);
    for(auto* S:{Enter,Exit}){Transition(S,Fall,TEXT("bFallingForward"),.08f);Transition(S,BackFall,TEXT("bFallingBackward"),.08f);}
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);FCompilerResultsLog Log;FKismetEditorUtilities::CompileBlueprint(BP,EBlueprintCompileOptions::None,&Log);if(Log.NumErrors)return FString::Printf(TEXT("ERROR: own motion graph errors=%d"),Log.NumErrors);
    Save(BP);return FString::Printf(TEXT("SUCCESS: own run samples=%d; own forward/left/right crouch, supported idle and 0.4s authored entry/exit"),ReplacedRun);
}

FString UGlistLocomotionBuilder::AllowCrouchTransitionJumps(const FString& AnimBlueprintPath)
{
    auto* BP=LoadObject<UAnimBlueprint>(nullptr,*AnimBlueprintPath);if(!BP)return TEXT("ERROR: missing animation blueprint");
    TArray<UEdGraph*> Graphs;BP->GetAllGraphs(Graphs);UAnimationStateMachineGraph* SM=nullptr;TMap<FString,UAnimStateNode*> States;
    for(auto* G:Graphs)if(auto* M=Cast<UAnimationStateMachineGraph>(G))if(M->GetFName()==TEXT("Movement"))SM=M;
    if(!SM)return TEXT("ERROR: missing movement graph");
    for(UEdGraphNode* N:SM->Nodes)if(auto* S=Cast<UAnimStateNode>(N))States.Add(S->BoundGraph->GetName(),S);
    for(const FString Name:{TEXT("CrouchEnter"),TEXT("CrouchExit"),TEXT("JumpRise"),TEXT("BackJumpRise")})if(!States.Contains(Name))return TEXT("ERROR: missing stance state ")+Name;
    BP->Modify();int32 Added=0;
    for(const FString Name:{TEXT("CrouchEnter"),TEXT("CrouchExit")})for(const FString Target:{TEXT("JumpRise"),TEXT("BackJumpRise")})
    {
        bool Exists=false;for(UEdGraphNode* N:SM->Nodes)if(auto* T=Cast<UAnimStateTransitionNode>(N))Exists|=T->GetPreviousState()==States[Name]&&T->GetNextState()==States[Target];
        if(!Exists){Transition(States[Name],States[Target],Target==TEXT("JumpRise")?TEXT("bJumpForward"):TEXT("bJumpBackward"),.06f);++Added;}
    }
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);FCompilerResultsLog Log;FKismetEditorUtilities::CompileBlueprint(BP,EBlueprintCompileOptions::None,&Log);if(Log.NumErrors)return TEXT("ERROR: stance interrupt compile failed");Save(BP);
    return FString::Printf(TEXT("SUCCESS: stance jump interrupts=%d"),Added);
}

FString UGlistLocomotionBuilder::UpdateLandingRecovery(const FString& AnimBlueprintPath, const FString& GaitPath, const FString& CrouchPath, float WalkSpeed, float SprintSpeed, float CrouchSpeed)
{
    auto* BP = LoadObject<UAnimBlueprint>(nullptr, *AnimBlueprintPath);
    auto* Gait = LoadObject<UBlendSpace>(nullptr, *GaitPath);
    auto* Crouch = LoadObject<UBlendSpace>(nullptr, *CrouchPath);
    if (!BP || !Gait || !Crouch || WalkSpeed <= 0.f || SprintSpeed <= WalkSpeed || CrouchSpeed <= 0.f)
        return TEXT("ERROR: missing animation assets or invalid speeds");

    TArray<UEdGraph*> Graphs;
    BP->GetAllGraphs(Graphs);
    TArray<UAnimStateTransitionNode*> Recoveries;
    for (auto* Graph : Graphs)
    {
        if (!Graph->IsA<UAnimationStateMachineGraph>() || Graph->GetFName() != TEXT("Movement"))
            continue;
        for (UEdGraphNode* Node : Graph->Nodes)
        {
            auto* TransitionNode = Cast<UAnimStateTransitionNode>(Node);
            if (!TransitionNode) continue;
            const auto* From = Cast<UAnimStateNode>(TransitionNode->GetPreviousState());
            const auto* To = Cast<UAnimStateNode>(TransitionNode->GetNextState());
            if (From && To && To->BoundGraph->GetFName() == TEXT("Grounded") &&
                (From->BoundGraph->GetFName() == TEXT("Landing") || From->BoundGraph->GetFName() == TEXT("BackLanding")))
            {
                Recoveries.Add(TransitionNode);
            }
        }
    }
    if (Recoveries.Num() != 2) return TEXT("ERROR: expected front and back landing recoveries");

    BP->Modify();
    for (auto* Recovery : Recoveries)
    {
        Recovery->Modify();
        Recovery->CrossfadeDuration = .22f;
        Recovery->BlendMode = EAlphaBlendOption::HermiteCubic;
    }
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    FCompilerResultsLog Log;
    FKismetEditorUtilities::CompileBlueprint(BP, EBlueprintCompileOptions::None, &Log);
    if (Log.NumErrors) return TEXT("ERROR: landing graph compilation failed");
    auto* Defaults = CastChecked<UGlistAnimInstance>(BP->GeneratedClass->GetDefaultObject());
    Defaults->LandingDuration = .42f;

    // Close the seam in the backwards walk. Keep the sequence duration and sample rate.
    TSet<UAnimSequence*> BackwardWalks;
    for (int32 Index = 0; Index < Gait->GetNumberOfBlendSamples(); ++Index)
    {
        UAnimSequence* Anim = Gait->GetBlendSample(Index).Animation;
        if (Anim && Anim->GetFName() == TEXT("A_Walk_Backward")) BackwardWalks.Add(Anim);
    }
    for (auto* Anim : BackwardWalks)
    {
        const auto* Data = Anim->GetDataModel();
        const int32 Last = Data->GetNumberOfKeys() - 1;
        if (Last < 6) continue;
        const int32 BlendStart = Last - 4;
        auto& Controller = Anim->GetController();
        Controller.OpenBracket(NSLOCTEXT("Glist", "SmoothBackLoop", "Close backward stride seam"));
        const auto& Ref = Anim->GetSkeleton()->GetReferenceSkeleton();
        for (int32 BoneIndex = 0; BoneIndex < Ref.GetNum(); ++BoneIndex)
        {
            const FName Bone = Ref.GetBoneName(BoneIndex);
            if (!Data->IsValidBoneTrackName(Bone)) continue;
            TArray<FTransform> Keys;
            Data->GetBoneTrackTransforms(Bone, Keys);
            if (Keys.Num() != Last + 1 || Keys[0].Equals(Keys.Last(), .0001f)) continue;
            const FQuat RotationDelta = Keys[0].GetRotation() * Keys.Last().GetRotation().Inverse();
            const FVector PositionDelta = Keys[0].GetLocation() - Keys.Last().GetLocation();
            const FVector ScaleDelta = Keys[0].GetScale3D() - Keys.Last().GetScale3D();
            TArray<FVector3f> Positions, Scales;
            TArray<FQuat4f> Rotations;
            for (int32 Frame = 0; Frame <= Last; ++Frame)
            {
                const float Weight = FMath::SmoothStep(float(BlendStart), float(Last), float(Frame));
                const auto& Key = Keys[Frame];
                Positions.Emplace(Key.GetLocation() + PositionDelta * Weight);
                Rotations.Emplace((FQuat::Slerp(FQuat::Identity, RotationDelta, Weight) * Key.GetRotation()).GetNormalized());
                Scales.Emplace(Key.GetScale3D() + ScaleDelta * Weight);
            }
            Controller.SetBoneTrackKeys(Bone, Positions, Rotations, Scales);
        }
        Controller.CloseBracket();
        FootCurves(Anim, true);
        Anim->PostEditChange();
        Save(Anim);
    }

    // Keep samples at the capsule speeds with margin for float axes and double sample coordinates.
    for (auto* Blend : {Gait, Crouch})
    {
        Blend->Modify();
        const float OldOuterRadius = Blend->GetBlendParameter(0).Max;
        const float NewOuterRadius = Blend == Gait ? SprintSpeed : CrouchSpeed;
        const float AxisLimit = FMath::CeilToFloat(NewOuterRadius) + 1.f;
        for (int32 Index = 0; Index < Blend->GetNumberOfBlendSamples(); ++Index)
        {
            auto& Sample = const_cast<FBlendSample&>(Blend->GetBlendSample(Index));
            const float Radius = Sample.SampleValue.Size2D();
            if (Radius > 1.f)
            {
                const float Target = Blend == Gait && Radius < OldOuterRadius * .8f ? WalkSpeed : NewOuterRadius;
                Sample.SampleValue *= Target / Radius;
            }
        }
        for (int32 Axis = 0; Axis < 2; ++Axis)
        {
            auto& Parameter = const_cast<FBlendParameter&>(Blend->GetBlendParameter(Axis));
            Parameter.Min = -AxisLimit;
            Parameter.Max = AxisLimit;
            Blend->InterpolationParam[Axis].InterpolationTime = Blend == Gait ? .075f : .085f;
        }
        Blend->TargetWeightInterpolationSpeedPerSec = 12.f;
        Blend->ValidateSampleData();
        for (int32 Index = 0; Index < Blend->GetNumberOfBlendSamples(); ++Index)
            if (!Blend->GetBlendSample(Index).bIsValid) return TEXT("ERROR: invalid locomotion blend sample");
        Blend->ResampleData();
        Blend->PostEditChange();
        Save(Blend);
    }
    Save(BP);
    return TEXT("SUCCESS: grounded crossfade updated; gait and crouch samples follow capsule speeds");
}
