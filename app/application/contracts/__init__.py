"""Input and output boundary models used by application interactors.

Clean Architecture (Uncle Bob):
- Input contracts  → data crossing the inward boundary (controller → use case)
- Output contracts → data crossing the outward boundary (use case → controller)

All contracts are frozen dataclasses — pure value objects with no behaviour.
"""

# -- Authentication -------------------------------------------------------------
from app.application.contracts.authentication_contracts import (
    RegisterUserInput,
    LoginUserInput,
    TokenOutput,
)

# -- Profile / Social / XP ------------------------------------------------------
from app.application.contracts.profile_contracts import (
    UserIdentity,
    SendFriendRequestInput,
    RespondFriendRequestInput,
    UpdateDailyGoalInput,
    XpLogEntry,
    ProfileOutput,
    IncomingFriendRequestsOutput,
    OkOutput,
    XpLogsOutput,
    GoalOutput,
    UpdateGoalOutput,
    RecoverStreakOutput,
)

# -- Practice -----------------------------------------------------------------
from app.application.contracts.practice_contracts import (
    PracticeInput,
    GenerateChallengeInput,
    GenerateAdaptiveChallengeInput,
    SubmitChallengeInput,
    StoryMessageInput,
    AnalyzeSentenceInput,
    LeaderboardOutput,
    PracticeOutput,
    ChallengeOutput,
    SubmitChallengeOutput,
    StoryStartOutput,
    StoryMessageOutput,
    SentenceAnalysisOutput,
)

# -- Learning (step & legacy lessons) ------------------------------------------
from app.application.contracts.learning_contracts import (
    StartLessonInput,
    SubmitLegacyLessonInput,
    SubmitLessonAnswerInput,
    LessonLanguageProgress,
    LessonProgressOutput,
    StartLegacyLessonOutput,
    LessonQuestionResult,
    SubmitLegacyLessonOutput,
    GetLegacyLessonOutput,
    LessonContent,
    LessonAnswerRecord,
    StepAttemptOutput,
    ProgressInfo,
    StepAnswerOutput,
)

# -- Review (SRS) ---------------------------------------------------------------
from app.application.contracts.review_contracts import (
    DueReviewsInput,
    SubmitReviewsInput,
    DueReviewItem,
    DueReviewsOutput,
    ReviewResult,
    SubmitReviewOutput,
)

# -- Analytics -----------------------------------------------------------------
from app.application.contracts.analytics_contracts import (
    AnalyticsSummaryOutput,
    AdvancedAnalyticsOutput,
    RecommendationOutput,
)

# -- Speaking -------------------------------------------------------------------
from app.application.contracts.speaking_contracts import (
    StartSpeakingSessionInput,
    ConnectSdpInput,
    StartSpeakingOutput,
    LogTurnOutput,
    SpeakingTurnOutput,
    SpeakingSessionOutput,
    EndSpeakingOutput,
)

# -- Battle ---------------------------------------------------------------------
from app.application.contracts.battle_contracts import (
    CreateLobbyInput,
    JoinLobbyInput,
    LobbyOutput,
    JoinLobbyOutput,
)

# -- Learning Plan (DAG modules) ------------------------------------------------
from app.application.contracts.learning_plan_contracts import (
    CriterionPlanStatus,
    CriterionSessionStatus,
    AttemptStats,
    CriterionProgressRecord,
    ModuleNodeOutput,
    LearningPlanOutput,
    CriterionLessonOutput,
    ModuleAttemptStartOutput,
    ModuleSessionOutput,
    ExerciseResultOutput,
    CompleteModuleOutput,
    ModuleHistoryOutput,
    CriterionHistoryOutput,
)

__all__ = [
    # auth
    "RegisterUserInput", "LoginUserInput", "TokenOutput",
    # profile
    "UserIdentity", "SendFriendRequestInput", "RespondFriendRequestInput",
    "UpdateDailyGoalInput", "XpLogEntry", "ProfileOutput",
    "IncomingFriendRequestsOutput", "OkOutput", "XpLogsOutput",
    "GoalOutput", "UpdateGoalOutput", "RecoverStreakOutput",
    # practice
    "PracticeInput", "GenerateChallengeInput", "GenerateAdaptiveChallengeInput",
    "SubmitChallengeInput", "StoryMessageInput", "AnalyzeSentenceInput",
    "LeaderboardOutput", "PracticeOutput", "ChallengeOutput",
    "SubmitChallengeOutput", "StoryStartOutput", "StoryMessageOutput",
    "SentenceAnalysisOutput",
    # learning
    "StartLessonInput", "SubmitLegacyLessonInput", "SubmitLessonAnswerInput",
    "LessonLanguageProgress", "LessonProgressOutput", "StartLegacyLessonOutput",
    "LessonQuestionResult", "SubmitLegacyLessonOutput", "GetLegacyLessonOutput",
    "LessonContent", "LessonAnswerRecord", "StepAttemptOutput",
    "ProgressInfo", "StepAnswerOutput",
    # review
    "DueReviewsInput", "SubmitReviewsInput", "DueReviewItem", "DueReviewsOutput",
    "ReviewResult", "SubmitReviewOutput",
    # analytics
    "AnalyticsSummaryOutput", "AdvancedAnalyticsOutput", "RecommendationOutput",
    # speaking
    "StartSpeakingSessionInput", "ConnectSdpInput", "StartSpeakingOutput",
    "LogTurnOutput", "SpeakingTurnOutput", "SpeakingSessionOutput",
    "EndSpeakingOutput",
    # battle
    "CreateLobbyInput", "JoinLobbyInput", "LobbyOutput", "JoinLobbyOutput",
    # learning plan
    "CriterionPlanStatus", "CriterionSessionStatus", "AttemptStats",
    "CriterionProgressRecord", "ModuleNodeOutput", "LearningPlanOutput",
    "CriterionLessonOutput", "ModuleAttemptStartOutput", "ModuleSessionOutput",
    "ExerciseResultOutput", "CompleteModuleOutput", "ModuleHistoryOutput",
    "CriterionHistoryOutput",
]
