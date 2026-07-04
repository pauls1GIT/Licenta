/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { StartModuleRequest } from '../models/StartModuleRequest';
import type { SubmitExerciseRequest } from '../models/SubmitExerciseRequest';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class LearningPlanService {
    /**
     * Get Plan
     * Return the full learning plan DAG for a language with per-user progress.
     * @param language
     * @returns any Successful Response
     * @throws ApiError
     */
    public static getPlanApiLearningPlanLanguageGet(
        language: string,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/learning-plan/{language}',
            path: {
                'language': language,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Start Module
     * Start a new LEARN or REVISION attempt on a module for a specific target language.
     * @param requestBody
     * @returns any Successful Response
     * @throws ApiError
     */
    public static startModuleApiLearningPlanStartPost(
        requestBody: StartModuleRequest,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/learning-plan/start',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Get Module Session
     * Get the current session state and a freshly generated exercise.
     *
     * Pass ?criterion_id=<id> to force the exercise to target a specific criterion.
     * @param attemptId
     * @param criterionId Target a specific criterion for the next exercise
     * @returns any Successful Response
     * @throws ApiError
     */
    public static getModuleSessionApiLearningPlanSessionAttemptIdGet(
        attemptId: string,
        criterionId?: (string | null),
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/learning-plan/session/{attempt_id}',
            path: {
                'attempt_id': attemptId,
            },
            query: {
                'criterion_id': criterionId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Submit Exercise
     * Submit an answer. The backend evaluates it, updates criterion progress, and awards XP.
     * @param attemptId
     * @param requestBody
     * @returns any Successful Response
     * @throws ApiError
     */
    public static submitExerciseApiLearningPlanSessionAttemptIdSubmitPost(
        attemptId: string,
        requestBody: SubmitExerciseRequest,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/learning-plan/session/{attempt_id}/submit',
            path: {
                'attempt_id': attemptId,
            },
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Complete Module
     * Explicitly mark a module as complete (only if all criteria are passed).
     * @param attemptId
     * @returns any Successful Response
     * @throws ApiError
     */
    public static completeModuleApiLearningPlanSessionAttemptIdCompletePost(
        attemptId: string,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/learning-plan/session/{attempt_id}/complete',
            path: {
                'attempt_id': attemptId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Start Revision
     * Start a revision attempt on an already-completed module.
     * @param moduleId
     * @param language
     * @returns any Successful Response
     * @throws ApiError
     */
    public static startRevisionApiLearningPlanModuleIdRevisePost(
        moduleId: string,
        language: string,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/learning-plan/{module_id}/revise',
            path: {
                'module_id': moduleId,
            },
            query: {
                'language': language,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Get Module History
     * Return the full learning history for a module: all attempts with stats and lifetime criterion progress.
     * @param language
     * @param moduleId
     * @returns any Successful Response
     * @throws ApiError
     */
    public static getModuleHistoryApiLearningPlanLanguageModuleIdHistoryGet(
        language: string,
        moduleId: string,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/learning-plan/{language}/{module_id}/history',
            path: {
                'language': language,
                'module_id': moduleId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Get Criterion History
     * Return the full exercise-by-exercise history for a single criterion across all attempts.
     * @param language
     * @param moduleId
     * @param criterionId
     * @returns any Successful Response
     * @throws ApiError
     */
    public static getCriterionHistoryApiLearningPlanLanguageModuleIdHistoryCriterionIdGet(
        language: string,
        moduleId: string,
        criterionId: string,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/learning-plan/{language}/{module_id}/history/{criterion_id}',
            path: {
                'language': language,
                'module_id': moduleId,
                'criterion_id': criterionId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Get Criterion Lesson
     * Return (and lazily generate) the lesson for a specific module criterion.
     *
     * Lessons are NOT user-specific — they are shared content generated once
     * per (module_id, criterion_id, language) triple.  The first call may take
     * a few seconds while the LLM generates the lesson; subsequent calls are
     * instant (served from the database).
     * @param language
     * @param moduleId
     * @param criterionId
     * @returns any Successful Response
     * @throws ApiError
     */
    public static getCriterionLessonApiLearningPlanLanguageModuleIdLessonsCriterionIdGet(
        language: string,
        moduleId: string,
        criterionId: string,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/learning-plan/{language}/{module_id}/lessons/{criterion_id}',
            path: {
                'language': language,
                'module_id': moduleId,
                'criterion_id': criterionId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
