/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CreateLobbyRequest } from '../models/CreateLobbyRequest';
import type { JoinLobbyResponse } from '../models/JoinLobbyResponse';
import type { LobbyResponse } from '../models/LobbyResponse';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class BattleService {
    /**
     * Create Lobby
     * @param requestBody
     * @returns LobbyResponse Successful Response
     * @throws ApiError
     */
    public static createLobbyApiBattleLobbyPost(
        requestBody: CreateLobbyRequest,
    ): CancelablePromise<LobbyResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/battle/lobby',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Join Lobby
     * @param code
     * @returns JoinLobbyResponse Successful Response
     * @throws ApiError
     */
    public static joinLobbyApiBattleLobbyCodeJoinPost(
        code: string,
    ): CancelablePromise<JoinLobbyResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/battle/lobby/{code}/join',
            path: {
                'code': code,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Get Lobby
     * @param lobbyId
     * @returns LobbyResponse Successful Response
     * @throws ApiError
     */
    public static getLobbyApiBattleLobbyLobbyIdGet(
        lobbyId: string,
    ): CancelablePromise<LobbyResponse> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/battle/lobby/{lobby_id}',
            path: {
                'lobby_id': lobbyId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
