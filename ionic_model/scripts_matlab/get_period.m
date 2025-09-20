% function p = get_period(X, tol)
    % if nargin < 2
    %     tol = 1e-6; % Default tolerance
    % end
%     N = length(X);
%     p = NaN; % Default if no period is found
%     for k = 1:floor(N/2)
%         if mod(N, k) == 0
%             block = X(1:k);
%             % Replicate the block to the length of X
%             tiled = repmat(block, 1, N/k);
%             if all(abs(X(1:k) - tiled) < tol)
%                 p = k;
%                 return;
%             end
%         end
%     end
% end

function per = get_period(phis, s)
    per = NaN;
    p = phis(end);
    for i = 2:floor(length(phis)/2)
        q = phis(end - i + 1);
        if abs(p - q) < s 
            per = i - 1;
            if abs(q - phis(end - i + 1 - per) ) < s
                return;
            else 
                per = NaN;
                return;
            end
        end
    end
end