/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class AnalyticsService {
    /**
     * Analytics Summary
     * Basic analytics: completed lessons/challenges, avg durations, active days.
     * @returns any Successful Response
     * @throws ApiError
     */
    public static analyticsSummaryApiAnalyticsSummaryGet(): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/analytics/summary',
        });
    }
    /**
     * Analytics Advanced
     * Advanced analytics: includes mastery overview, weakest/strongest topics, XP breakdown.
     * @returns any Successful Response
     * @throws ApiError
     */
    public static analyticsAdvancedApiAnalyticsAdvancedGet(): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/analytics/advanced',
        });
    }
    /**
     * Analytics Recommendation
     * Returns the next recommended activity based on due reviews, daily goal, and mastery.
     * @returns any Successful Response
     * @throws ApiError
     */
    public static analyticsRecommendationApiAnalyticsRecommendationGet(): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/analytics/recommendation',
        });
    }
}
